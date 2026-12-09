from datetime import datetime, timezone
import json
import threading
import time
from typing import Any, Dict, List, Optional
import uuid
import cv2
import numpy as np
from app.core.config import BASE_DIR, get_settings
from app.core.logging import logger
from app.database.session import SessionLocal
from app.models.entities import Camera, DetectionEvent, Incident, WorkerSession, Zone
from app.services.evidence_service import save_incident_evidence
from app.services.settings_service import get_runtime_settings
from app.vision.capture import VideoCaptureManager
from app.vision.detector import BaseDetectionAdapter, create_detection_adapter
from app.vision.near_miss_radar import NearMissRadar, RiskWeights
from app.vision.renderer import annotate_frame
from app.vision.tracker import WorkerTracker
from app.vision.types import FrameTelemetry
from app.vision.verifier import IncidentVerifier
from app.vision.zones import ZoneMonitor
from app.websocket.manager import ws_manager


class CameraWorker:
    def __init__(self, camera_id: str, source_type: str, source_uri: str) -> None:
        self.camera_id = camera_id
        self.source_type = source_type
        self.source_uri = source_uri
        self.stop_event = threading.Event()
        self.thread: Optional[threading.Thread] = None
        self.latest_jpeg: Optional[bytes] = None
        self.latest_telemetry: Optional[Dict[str, Any]] = None
        self.lock = threading.Lock()


class MonitoringOrchestrator:
    """Coordinates background camera processing using a single shared detection adapter."""

    def __init__(self) -> None:
        self._workers: Dict[str, CameraWorker] = {}
        self._lock = threading.Lock()
        self._detector: Optional[BaseDetectionAdapter] = None
        self._detector_key: Optional[str] = None

    def _get_detector(self, vision_mode: str, model_path_str: str) -> BaseDetectionAdapter:
        key = f"{vision_mode}:{model_path_str}"
        if self._detector is None or self._detector_key != key:
            model_path = (BASE_DIR / model_path_str).resolve()
            self._detector = create_detection_adapter(vision_mode, model_path)
            self._detector_key = key
        return self._detector

    def reload_detector(self) -> None:
        with self._lock:
            self._detector = None
            self._detector_key = None

    def start_camera(self, camera_id: str) -> bool:
        with self._lock:
            if camera_id in self._workers and not self._workers[camera_id].stop_event.is_set():
                return True

            db = SessionLocal()
            try:
                cam = db.query(Camera).filter(Camera.id == camera_id).first()
                if not cam:
                    return False
                worker = CameraWorker(cam.id, cam.source_type, cam.source_uri)
                cam.status = "starting"
                db.commit()
            finally:
                db.close()

            worker.thread = threading.Thread(
                target=self._run_loop, args=(worker,), daemon=True, name=f"cam-{camera_id}"
            )
            self._workers[camera_id] = worker
            worker.thread.start()
            return True

    def stop_camera(self, camera_id: str) -> bool:
        with self._lock:
            worker = self._workers.get(camera_id)
            if not worker:
                return False
            worker.stop_event.set()

        if worker.thread and worker.thread.is_alive():
            worker.thread.join(timeout=3.0)

        with worker.lock:
            worker.latest_jpeg = None
            worker.latest_telemetry = None
        with self._lock:
            self._workers.pop(camera_id, None)

        db = SessionLocal()
        try:
            cam = db.query(Camera).filter(Camera.id == camera_id).first()
            if cam:
                cam.status = "offline"
                cam.fps = 0.0
                db.commit()
        finally:
            db.close()

        ws_manager.broadcast_from_thread(
            {"type": "camera_status", "camera_id": camera_id, "status": "offline"}
        )
        return True

    def stop_all(self) -> None:
        for cid in list(self._workers.keys()):
            self.stop_camera(cid)

    def get_status(self) -> Dict[str, Any]:
        active = {}
        for cid, w in self._workers.items():
            if not w.stop_event.is_set():
                with w.lock:
                    active[cid] = w.latest_telemetry or {"camera_id": cid, "status": "running"}
        return {
            "active_count": len(active),
            "cameras": active,
        }

    def get_latest_jpeg(self, camera_id: str) -> Optional[bytes]:
        worker = self._workers.get(camera_id)
        if not worker:
            return None
        with worker.lock:
            return worker.latest_jpeg

    def get_snapshot_jpeg(self, camera_id: str) -> Optional[bytes]:
        existing = self.get_latest_jpeg(camera_id)
        if existing:
            return existing
        db = SessionLocal()
        try:
            cam = db.query(Camera).filter(Camera.id == camera_id).first()
            if not cam:
                return None
            cap = VideoCaptureManager(cam.source_type, cam.source_uri, 640, 360)
            if cap.open():
                ok, frame = cap.read_frame()
                cap.release()
                if ok and frame is not None:
                    _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                    return buf.tobytes()
        finally:
            db.close()
        return None

    def _load_zones(self, camera_id: str) -> List[Dict[str, Any]]:
        db = SessionLocal()
        try:
            rows = db.query(Zone).filter(Zone.camera_id == camera_id).all()
            return [
                {
                    "id": z.id,
                    "name": z.name,
                    "severity": z.severity,
                    "is_restricted": z.is_restricted,
                    "is_hazardous": z.is_hazardous,
                    "required_ppe": json.loads(z.required_ppe_json or "[]"),
                    "polygon": json.loads(z.polygon_json or "[]"),
                }
                for z in rows
            ]
        finally:
            db.close()

    def _run_loop(self, worker: CameraWorker) -> None:
        settings = get_settings()
        db = SessionLocal()
        try:
            runtime_cfg = get_runtime_settings(db)
        finally:
            db.close()

        width = int(runtime_cfg.get("process_width", settings.PROCESS_WIDTH))
        height = int(runtime_cfg.get("process_height", settings.PROCESS_HEIGHT))
        cap = VideoCaptureManager(worker.source_type, worker.source_uri, width=width, height=height)

        if not cap.open():
            self._update_camera_db(worker.camera_id, "error", 0.0, 0.0)
            ws_manager.broadcast_from_thread(
                {"type": "camera_status", "camera_id": worker.camera_id, "status": "error"}
            )
            return

        self._update_camera_db(worker.camera_id, "online", 0.0, 0.0)
        ws_manager.broadcast_from_thread(
            {"type": "camera_status", "camera_id": worker.camera_id, "status": "online"}
        )

        tracker = WorkerTracker()
        zone_monitor = ZoneMonitor()
        weights = RiskWeights(
            missing_helmet=float(runtime_cfg.get("risk_weight_missing_helmet", 25.0)),
            missing_vest=float(runtime_cfg.get("risk_weight_missing_vest", 20.0)),
            restricted_zone=float(runtime_cfg.get("risk_weight_restricted_zone", 30.0)),
            vehicle_proximity=float(runtime_cfg.get("risk_weight_vehicle_proximity", 35.0)),
            repeat_violation=float(runtime_cfg.get("risk_weight_repeat_violation", 15.0)),
            proximity_warning_px=float(runtime_cfg.get("proximity_warning_px", 140.0)),
        )
        radar = NearMissRadar(weights=weights)
        verifier = IncidentVerifier(
            verification_frames=int(runtime_cfg.get("verification_frames", 3)),
            cooldown_seconds=int(runtime_cfg.get("alert_cooldown_seconds", 20)),
        )

        frame_skip = max(1, int(runtime_cfg.get("frame_skip", 2)))
        conf_threshold = float(runtime_cfg.get("confidence_threshold", 0.45))
        blur_faces = bool(runtime_cfg.get("blur_faces_in_evidence", True))
        detector = self._get_detector(
            str(runtime_cfg.get("vision_mode", "auto")),
            str(runtime_cfg.get("ppe_model_path", settings.PPE_MODEL_PATH)),
        )

        frame_counter = 0
        last_zones_refresh = 0.0
        zones: List[Dict[str, Any]] = []
        last_workers = []
        last_vehicles = []
        last_latency = 0.0

        while not worker.stop_event.is_set():
            loop_start = time.perf_counter()
            ok, frame = cap.read_frame()
            if not ok or frame is None:
                self._update_camera_db(worker.camera_id, "reconnecting", 0.0, 0.0)
                time.sleep(1.0)
                continue

            now = time.monotonic()
            if now - last_zones_refresh > 3.0:
                zones = self._load_zones(worker.camera_id)
                last_zones_refresh = now

            frame_counter += 1
            if frame_counter % frame_skip == 1 or frame_skip == 1:
                detections, last_latency = detector.detect(frame, conf_threshold=conf_threshold)
                last_workers, last_vehicles = tracker.update(detections)
                transitions, worker_zones = zone_monitor.evaluate(
                    worker.camera_id, last_workers, zones, width, height
                )

                for tr in transitions:
                    self._record_zone_event(tr)

                for w_obj in last_workers:
                    wz = worker_zones.get(w_obj.track_id, [])
                    assessment = radar.assess_worker(w_obj, last_vehicles, wz)
                    verification = verifier.evaluate(worker.camera_id, assessment)
                    if verification.stage == "confirmed":
                        radar.record_confirmed_incident(w_obj.track_id)
                        self._persist_confirmed_incident(
                            camera_id=worker.camera_id,
                            assessment=assessment,
                            frame=frame,
                            workers=last_workers,
                            buffered_frames=cap.get_buffered_frames(),
                            blur_faces=blur_faces,
                            is_demo=detector.is_demo or worker.source_type == "demo",
                        )

            elapsed = max(0.001, time.perf_counter() - loop_start)
            fps = round(min(30.0, 1.0 / elapsed), 1)
            compliant = sum(1 for w_obj in last_workers if w_obj.has_helmet and w_obj.has_vest)
            comp_rate = round((compliant / len(last_workers)) * 100.0, 1) if last_workers else 100.0

            telemetry = FrameTelemetry(
                camera_id=worker.camera_id,
                fps=fps,
                inference_latency_ms=last_latency,
                resolution=f"{width}x{height}",
                active_workers=len(last_workers),
                compliant_workers=compliant,
                compliance_rate=comp_rate,
                vision_mode=detector.mode_name,
                is_demo=detector.is_demo or worker.source_type == "demo",
                timestamp=datetime.now(timezone.utc).isoformat(),
                detections_summary={
                    "workers": len(last_workers),
                    "vehicles": len(last_vehicles),
                },
            )

            annotated = annotate_frame(frame, last_workers, last_vehicles, zones, telemetry)
            _, jpeg_buf = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 75])

            telemetry_dict = {
                "type": "telemetry",
                "camera_id": telemetry.camera_id,
                "fps": telemetry.fps,
                "inference_latency_ms": telemetry.inference_latency_ms,
                "resolution": telemetry.resolution,
                "active_workers": telemetry.active_workers,
                "compliant_workers": telemetry.compliant_workers,
                "compliance_rate": telemetry.compliance_rate,
                "vision_mode": telemetry.vision_mode,
                "is_demo": telemetry.is_demo,
                "timestamp": telemetry.timestamp,
                "workers": [
                    {
                        "track_id": w_obj.track_id,
                        "has_helmet": w_obj.has_helmet,
                        "has_vest": w_obj.has_vest,
                        "risk_level": w_obj.risk_level,
                        "risk_score": w_obj.risk_score,
                        "zones": w_obj.zones_inside,
                        "violations": w_obj.active_violations,
                    }
                    for w_obj in last_workers
                ],
            }

            with worker.lock:
                worker.latest_jpeg = jpeg_buf.tobytes()
                worker.latest_telemetry = telemetry_dict

            if frame_counter % 3 == 0:
                self._update_camera_db(worker.camera_id, "online", fps, last_latency)
                ws_manager.broadcast_from_thread(telemetry_dict)

            # Target ~15 FPS loop pacing on CPU to keep laptop responsive
            sleep_for = max(0.01, 0.065 - (time.perf_counter() - loop_start))
            time.sleep(sleep_for)

        cap.release()

    def _update_camera_db(self, camera_id: str, status: str, fps: float, latency_ms: float) -> None:
        db = SessionLocal()
        try:
            cam = db.query(Camera).filter(Camera.id == camera_id).first()
            if cam:
                cam.status = status
                cam.fps = fps
                cam.latency_ms = latency_ms
                db.commit()
        finally:
            db.close()

    def _record_zone_event(self, tr: Any) -> None:
        db = SessionLocal()
        try:
            db.add(
                DetectionEvent(
                    id=f"evt-{uuid.uuid4().hex[:12]}",
                    camera_id=tr.camera_id,
                    zone_id=tr.zone_id,
                    event_type=f"zone_{tr.event}",
                    confidence=1.0,
                    metadata_json=json.dumps({"track_id": tr.track_id, "zone_name": tr.zone_name}),
                )
            )
            db.commit()
        finally:
            db.close()

    def _persist_confirmed_incident(
        self,
        camera_id: str,
        assessment: Any,
        frame: np.ndarray,
        workers: List[Any],
        buffered_frames: List[np.ndarray],
        blur_faces: bool,
        is_demo: bool,
    ) -> None:
        inc_id = f"inc-{uuid.uuid4().hex[:10]}"
        img_name, vid_name = save_incident_evidence(
            inc_id, frame, workers, buffered_frames, blur_faces=blur_faces
        )

        violation_title = " + ".join(assessment.violations[:2]) if assessment.violations else "Safety Violation"
        db = SessionLocal()
        try:
            ws_sess = (
                db.query(WorkerSession)
                .filter(WorkerSession.camera_id == camera_id, WorkerSession.track_id == assessment.track_id)
                .first()
            )
            if not ws_sess:
                ws_sess = WorkerSession(
                    id=f"ws-{uuid.uuid4().hex[:10]}",
                    camera_id=camera_id,
                    track_id=assessment.track_id,
                    violation_count=1,
                    last_ppe_status=violation_title[:60],
                )
                db.add(ws_sess)
            else:
                ws_sess.violation_count += 1
                ws_sess.last_seen_at = datetime.now(timezone.utc)
                ws_sess.last_ppe_status = violation_title[:60]

            incident = Incident(
                id=inc_id,
                camera_id=camera_id,
                zone_id=assessment.zone_id,
                worker_track_id=assessment.track_id,
                violation_type=violation_title[:120],
                risk_level=assessment.risk_level,
                risk_score=assessment.risk_score,
                confidence=round(assessment.confidence, 3),
                explanation=assessment.explanation,
                risk_breakdown_json=json.dumps(assessment.breakdown),
                recommended_action=assessment.recommended_action,
                evidence_image_path=img_name,
                evidence_video_path=vid_name,
                status="New",
                is_demo=is_demo,
            )
            db.add(incident)
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.error("Failed to persist incident: %s", exc)
            return
        finally:
            db.close()

        ws_manager.broadcast_from_thread(
            {
                "type": "new_incident",
                "incident": {
                    "id": inc_id,
                    "camera_id": camera_id,
                    "worker_track_id": assessment.track_id,
                    "violation_type": violation_title,
                    "risk_level": assessment.risk_level,
                    "risk_score": assessment.risk_score,
                    "explanation": assessment.explanation,
                    "recommended_action": assessment.recommended_action,
                    "is_demo": is_demo,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            }
        )


orchestrator = MonitoringOrchestrator()
