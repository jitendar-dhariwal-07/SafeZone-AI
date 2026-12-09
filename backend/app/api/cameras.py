from pathlib import Path
from typing import List
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.core.config import BASE_DIR, get_settings
from app.core.security import UserContext, require_admin
from app.database.session import get_db
from app.models.entities import Camera
from app.schemas.schemas import CameraCreate, CameraOut
from app.services.monitor_service import orchestrator

router = APIRouter(prefix="/api/cameras", tags=["Cameras"])
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov"}


def _camera_out(camera: Camera) -> CameraOut:
    if camera.source_type in {"rtsp", "webcam", "video"}:
        source_uri = "[redacted]"
    else:
        source_uri = camera.source_uri
    return CameraOut(
        id=camera.id,
        name=camera.name,
        source_type=camera.source_type,
        source_uri=source_uri,
        location=camera.location,
        is_active=camera.is_active,
        status=camera.status,
        fps=camera.fps,
        latency_ms=camera.latency_ms,
        created_at=camera.created_at,
    )


@router.get("", response_model=List[CameraOut])
def list_cameras(db: Session = Depends(get_db)):
    cameras = db.query(Camera).order_by(Camera.created_at.asc()).all()
    return [_camera_out(camera) for camera in cameras]


@router.post("", response_model=CameraOut, status_code=status.HTTP_201_CREATED)
def create_camera(
    payload: CameraCreate,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    cam = Camera(
        id=f"cam-{uuid.uuid4().hex[:8]}",
        name=payload.name,
        source_type=payload.source_type,
        source_uri=payload.source_uri,
        location=payload.location,
        is_active=payload.is_active,
        status="offline",
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return _camera_out(cam)


@router.post("/upload", response_model=CameraOut, status_code=status.HTTP_201_CREATED)
async def upload_video_camera(
    name: str = Form(...),
    location: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    settings = get_settings()
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_VIDEO_EXTENSIONS))}",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read()
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit")

    upload_dir = (BASE_DIR / "sample_data" / "uploads").resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:10]}{ext}"
    dest = upload_dir / safe_name
    dest.write_bytes(content)

    cam = Camera(
        id=f"cam-{uuid.uuid4().hex[:8]}",
        name=name,
        source_type="video",
        source_uri=str(dest),
        location=location or "Uploaded Video",
        is_active=True,
        status="offline",
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return _camera_out(cam)


@router.get("/{camera_id}", response_model=CameraOut)
def get_camera(camera_id: str, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    return _camera_out(cam)


@router.delete("/{camera_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    orchestrator.stop_camera(camera_id)
    db.delete(cam)
    db.commit()
