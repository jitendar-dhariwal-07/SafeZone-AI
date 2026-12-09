from typing import Any, Dict, List
import cv2
import numpy as np
from app.vision.types import FrameTelemetry, TrackedWorker, VehicleObject

RISK_COLORS = {
    "LOW": (80, 200, 120),     # Green (BGR)
    "MEDIUM": (0, 180, 255),   # Amber (BGR)
    "HIGH": (68, 68, 239),     # Red (BGR)
}


def blur_faces_in_frame(frame: np.ndarray, workers: List[TrackedWorker]) -> np.ndarray:
    """Anonymizes worker faces in stored evidence by blurring the upper head region."""
    out = frame.copy()
    h, w = out.shape[:2]
    for worker in workers:
        x1 = max(0, int(worker.bbox.x1))
        y1 = max(0, int(worker.bbox.y1))
        x2 = min(w, int(worker.bbox.x2))
        y2 = min(h, int(worker.bbox.y1 + worker.bbox.height * 0.25))
        if x2 - x1 > 8 and y2 - y1 > 8:
            roi = out[y1:y2, x1:x2]
            k = max(15, ((x2 - x1) // 3) | 1)
            out[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (k, k), 0)
    return out


def annotate_frame(
    frame: np.ndarray,
    workers: List[TrackedWorker],
    vehicles: List[VehicleObject],
    zones: List[Dict[str, Any]],
    telemetry: FrameTelemetry,
) -> np.ndarray:
    """Renders bounding boxes, tracking IDs, zones, risk badges, and HUD onto the frame."""
    canvas = frame.copy()
    h, w = canvas.shape[:2]

    # Draw configured restricted/hazardous zones
    overlay = canvas.copy()
    for zone in zones:
        poly = zone.get("polygon", [])
        if len(poly) >= 3:
            pts = np.array([[int(px * w), int(py * h)] for px, py in poly], dtype=np.int32)
            color = RISK_COLORS.get(zone.get("severity", "MEDIUM"), (0, 180, 255))
            cv2.fillPoly(overlay, [pts], color)
            cv2.polylines(canvas, [pts], isClosed=True, color=color, thickness=2)
            label_pt = (int(pts[0][0]) + 6, max(18, int(pts[0][1]) + 18))
            cv2.putText(canvas, zone.get("name", "Zone"), label_pt, cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.14, canvas, 0.86, 0, canvas)

    # Draw vehicles/machinery
    for veh in vehicles:
        x1, y1, x2, y2 = veh.bbox.as_int_tuple()
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (255, 175, 50), 2)
        cv2.putText(
            canvas,
            f"{veh.label.upper()} ({veh.confidence:.2f})",
            (x1, max(16, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 190, 80),
            1,
            cv2.LINE_AA,
        )

    # Draw tracked workers & PPE status
    for worker in workers:
        x1, y1, x2, y2 = worker.bbox.as_int_tuple()
        color = RISK_COLORS.get(worker.risk_level, (80, 200, 120))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)

        ppe_tag = f"H:{'OK' if worker.has_helmet else 'NO'} V:{'OK' if worker.has_vest else 'NO'}"
        header = f"ID #{worker.track_id:02d} [{worker.risk_level}] {ppe_tag}"
        cv2.rectangle(canvas, (x1, max(0, y1 - 20)), (min(w, x1 + max(145, len(header) * 7)), y1), color, -1)
        cv2.putText(canvas, header, (x1 + 4, max(14, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (12, 14, 18), 1, cv2.LINE_AA)

        # Draw proximity line to nearest vehicle if warning threshold breached
        if worker.nearest_vehicle_px is not None and worker.nearest_vehicle_px < 140 and vehicles:
            wc = (int(worker.bbox.center[0]), int(worker.bbox.center[1]))
            nearest = min(
                vehicles,
                key=lambda v: (v.bbox.center[0] - wc[0]) ** 2 + (v.bbox.center[1] - wc[1]) ** 2,
            )
            vc = (int(nearest.bbox.center[0]), int(nearest.bbox.center[1]))
            cv2.line(canvas, wc, vc, (68, 68, 239), 2, cv2.LINE_AA)

    # Top HUD bar
    cv2.rectangle(canvas, (0, 0), (w, 28), (14, 18, 26), -1)
    hud_text = (
        f"FPS: {telemetry.fps:.1f} | Latency: {telemetry.inference_latency_ms:.1f}ms | "
        f"Workers: {telemetry.active_workers} | Compliance: {telemetry.compliance_rate:.0f}%"
    )
    cv2.putText(canvas, hud_text, (10, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (226, 232, 240), 1, cv2.LINE_AA)

    if telemetry.is_demo:
        cv2.rectangle(canvas, (w - 115, 4), (w - 8, 24), (0, 165, 255), -1)
        cv2.putText(canvas, "DEMO MODE", (w - 108, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (12, 14, 18), 2, cv2.LINE_AA)

    return canvas
