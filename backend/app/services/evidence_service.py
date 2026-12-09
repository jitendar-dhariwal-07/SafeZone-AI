from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Tuple
import cv2
import numpy as np
from app.core.config import get_settings
from app.core.logging import logger
from app.vision.renderer import blur_faces_in_frame
from app.vision.types import TrackedWorker


def save_incident_evidence(
    incident_id: str,
    frame: np.ndarray,
    workers: List[TrackedWorker],
    buffered_frames: List[np.ndarray],
    blur_faces: bool = True,
) -> Tuple[Optional[str], Optional[str]]:
    """Saves face-blurred evidence image and optional short MP4 clip."""
    settings = get_settings()
    evidence_dir = settings.resolved_evidence_dir

    safe_frame = blur_faces_in_frame(frame, workers) if blur_faces else frame
    img_filename = f"{incident_id}.jpg"
    img_path = evidence_dir / img_filename
    cv2.imwrite(str(img_path), safe_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])

    video_filename: Optional[str] = None
    if len(buffered_frames) >= 6:
        try:
            vid_name = f"{incident_id}.mp4"
            vid_path = evidence_dir / vid_name
            h, w = frame.shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(str(vid_path), fourcc, 10.0, (w, h))
            if writer.isOpened():
                for bf in buffered_frames[-30:]:
                    out_f = blur_faces_in_frame(bf, workers) if blur_faces else bf
                    writer.write(out_f)
                writer.release()
                video_filename = vid_name
        except Exception as exc:
            logger.warning("Could not write evidence video clip for %s: %s", incident_id, exc)

    return img_filename, video_filename


def resolve_evidence_path(filename: str) -> Optional[Path]:
    settings = get_settings()
    evidence_dir = settings.resolved_evidence_dir
    candidate = (evidence_dir / Path(filename).name).resolve()
    if candidate.parent == evidence_dir and candidate.exists():
        return candidate
    return None


def cleanup_expired_evidence(retention_days: int) -> int:
    settings = get_settings()
    evidence_dir = settings.resolved_evidence_dir
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))
    removed = 0
    for f in evidence_dir.iterdir():
        if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".mp4"):
            mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
            if mtime < cutoff:
                f.unlink(missing_ok=True)
                removed += 1
    return removed
