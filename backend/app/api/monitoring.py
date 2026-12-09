import asyncio
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.entities import Camera
from app.schemas.schemas import MonitoringControlRequest
from app.services.monitor_service import orchestrator

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@router.post("/start")
def start_monitoring(payload: MonitoringControlRequest, db: Session = Depends(get_db)):
    if payload.camera_id:
        ok = orchestrator.start_camera(payload.camera_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Camera not found")
        return {"status": "started", "camera_id": payload.camera_id}

    cams = db.query(Camera).filter(Camera.is_active.is_(True)).all()
    started = [c.id for c in cams if orchestrator.start_camera(c.id)]
    return {"status": "started", "cameras": started}


@router.post("/stop")
def stop_monitoring(payload: MonitoringControlRequest):
    if payload.camera_id:
        orchestrator.stop_camera(payload.camera_id)
        return {"status": "stopped", "camera_id": payload.camera_id}
    orchestrator.stop_all()
    return {"status": "stopped", "cameras": "all"}


@router.get("/status")
def monitoring_status():
    return orchestrator.get_status()


@router.get("/snapshot/{camera_id}")
def camera_snapshot(camera_id: str):
    jpeg = orchestrator.get_snapshot_jpeg(camera_id)
    if not jpeg:
        raise HTTPException(status_code=404, detail="Snapshot unavailable for camera")
    return Response(content=jpeg, media_type="image/jpeg")


@router.get("/stream/{camera_id}")
async def camera_mjpeg_stream(camera_id: str):
    async def frame_generator():
        while True:
            status = orchestrator.get_status()
            if camera_id not in status["cameras"]:
                break
            jpeg = orchestrator.get_latest_jpeg(camera_id)
            if jpeg:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
                )
            await asyncio.sleep(0.08)

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
