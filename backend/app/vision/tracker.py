from typing import Dict, List, Optional, Tuple
from app.vision.types import BoundingBox, Detection, TrackedWorker, VehicleObject


def compute_iou(a: BoundingBox, b: BoundingBox) -> float:
    ix1 = max(a.x1, b.x1)
    iy1 = max(a.y1, b.y1)
    ix2 = min(a.x2, b.x2)
    iy2 = min(a.y2, b.y2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    union = a.area + b.area - inter
    return inter / union if union > 0.0 else 0.0


def _overlap_ratio(inner: BoundingBox, outer: BoundingBox) -> float:
    ix1 = max(inner.x1, outer.x1)
    iy1 = max(inner.y1, outer.y1)
    ix2 = min(inner.x2, outer.x2)
    iy2 = min(inner.y2, outer.y2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    return inter / inner.area if inner.area > 0.0 else 0.0


class WorkerTracker:
    """Lightweight anonymous multi-object tracker (ByteTrack-style IoU association).

    Maintains short-term tracking IDs without any facial recognition or biometric storage.
    """

    def __init__(self, iou_threshold: float = 0.25, max_missing_frames: int = 12) -> None:
        self.iou_threshold = iou_threshold
        self.max_missing_frames = max_missing_frames
        self._next_id = 1
        self._tracks: Dict[int, TrackedWorker] = {}

    def update(self, detections: List[Detection]) -> Tuple[List[TrackedWorker], List[VehicleObject]]:
        person_dets = [d for d in detections if d.label in ("person", "worker")]
        ppe_dets = [d for d in detections if d.label in ("helmet", "no_helmet", "vest", "no_vest")]
        vehicle_dets = [d for d in detections if d.label in ("forklift", "vehicle", "machinery", "truck")]

        matched_track_ids = set()
        matched_det_indices = set()

        # Sort person detections by confidence (high confidence first, ByteTrack principle)
        sorted_indices = sorted(range(len(person_dets)), key=lambda i: person_dets[i].confidence, reverse=True)

        for det_idx in sorted_indices:
            det = person_dets[det_idx]
            best_tid: Optional[int] = None
            best_iou = self.iou_threshold
            for tid, track in self._tracks.items():
                if tid in matched_track_ids:
                    continue
                iou = compute_iou(track.bbox, det.bbox)
                if iou >= best_iou:
                    best_iou = iou
                    best_tid = tid

            if best_tid is not None:
                track = self._tracks[best_tid]
                track.bbox = det.bbox
                track.confidence = det.confidence
                track.frames_seen += 1
                track.frames_missing = 0
                matched_track_ids.add(best_tid)
                matched_det_indices.add(det_idx)

        # Create new anonymous tracks for unmatched detections
        for det_idx in sorted_indices:
            if det_idx in matched_det_indices:
                continue
            det = person_dets[det_idx]
            tid = self._next_id
            self._next_id += 1
            self._tracks[tid] = TrackedWorker(
                track_id=tid,
                bbox=det.bbox,
                confidence=det.confidence,
            )
            matched_track_ids.add(tid)

        # Age unmatched tracks & prune expired tracks
        expired = []
        for tid, track in self._tracks.items():
            if tid not in matched_track_ids:
                track.frames_missing += 1
                if track.frames_missing > self.max_missing_frames:
                    expired.append(tid)
        for tid in expired:
            del self._tracks[tid]

        active_workers = [t for t in self._tracks.values() if t.frames_missing == 0]
        self._associate_ppe(active_workers, ppe_dets)

        vehicles = [
            VehicleObject(track_id=idx + 1, label=v.label, bbox=v.bbox, confidence=v.confidence)
            for idx, v in enumerate(vehicle_dets)
        ]
        return active_workers, vehicles

    def _associate_ppe(self, workers: List[TrackedWorker], ppe_dets: List[Detection]) -> None:
        for worker in workers:
            worker.has_helmet = None
            worker.has_vest = None
            worker.helmet_conf = 0.0
            worker.vest_conf = 0.0

            # Expanded head region slightly above person bbox for helmets
            head_region = BoundingBox(
                worker.bbox.x1 - 6,
                worker.bbox.y1 - 14,
                worker.bbox.x2 + 6,
                worker.bbox.y1 + worker.bbox.height * 0.40,
            )
            torso_region = BoundingBox(
                worker.bbox.x1 - 4,
                worker.bbox.y1 + worker.bbox.height * 0.15,
                worker.bbox.x2 + 4,
                worker.bbox.y1 + worker.bbox.height * 0.78,
            )

            for ppe in ppe_dets:
                if ppe.label in ("helmet", "no_helmet"):
                    if _overlap_ratio(ppe.bbox, head_region) >= 0.30 or compute_iou(ppe.bbox, head_region) >= 0.12:
                        if ppe.confidence >= worker.helmet_conf:
                            worker.has_helmet = ppe.label == "helmet"
                            worker.helmet_conf = ppe.confidence
                elif ppe.label in ("vest", "no_vest"):
                    if _overlap_ratio(ppe.bbox, torso_region) >= 0.30 or compute_iou(ppe.bbox, torso_region) >= 0.12:
                        if ppe.confidence >= worker.vest_conf:
                            worker.has_vest = ppe.label == "vest"
                            worker.vest_conf = ppe.confidence

            # If a worker is detected but no helmet/vest was matched, mark as missing
            if worker.has_helmet is None:
                worker.has_helmet = False
            if worker.has_vest is None:
                worker.has_vest = False
