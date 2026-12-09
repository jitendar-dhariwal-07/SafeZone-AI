import csv
import io
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session
from app.core.security import UserContext, get_current_user, require_admin
from app.database.session import get_db
from app.models.entities import Incident
from app.schemas.schemas import IncidentOut, IncidentUpdate
from app.services.evidence_service import resolve_evidence_path

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def _to_incident_out(inc: Incident) -> IncidentOut:
    return IncidentOut(
        id=inc.id,
        camera_id=inc.camera_id,
        zone_id=inc.zone_id,
        worker_track_id=inc.worker_track_id,
        violation_type=inc.violation_type,
        risk_level=inc.risk_level,
        risk_score=inc.risk_score,
        confidence=inc.confidence,
        explanation=inc.explanation,
        risk_breakdown=json.loads(inc.risk_breakdown_json or "{}"),
        recommended_action=inc.recommended_action,
        has_evidence_image=bool(inc.evidence_image_path),
        has_evidence_video=bool(inc.evidence_video_path),
        status=inc.status,
        is_demo=inc.is_demo,
        reviewer_notes=inc.reviewer_notes or "",
        created_at=inc.created_at,
        updated_at=inc.updated_at,
    )


@router.get("", response_model=List[IncidentOut])
def list_incidents(
    search: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    camera_id: Optional[str] = Query(default=None),
    sort_by: str = Query(default="created_at"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(Incident)
    if risk_level:
        q = q.filter(Incident.risk_level == risk_level.upper())
    if status_filter:
        q = q.filter(Incident.status == status_filter)
    if camera_id:
        q = q.filter(Incident.camera_id == camera_id)
    if search:
        like = f"%{search}%"
        q = q.filter(
            or_(
                Incident.id.ilike(like),
                Incident.violation_type.ilike(like),
                Incident.explanation.ilike(like),
            )
        )

    if sort_by == "risk_score":
        q = q.order_by(desc(Incident.risk_score), desc(Incident.created_at))
    else:
        q = q.order_by(desc(Incident.created_at))

    return [_to_incident_out(i) for i in q.limit(limit).all()]


@router.get("/export/csv")
def export_incidents_csv(
    db: Session = Depends(get_db),
    _: UserContext = Depends(get_current_user),
):
    rows = db.query(Incident).order_by(desc(Incident.created_at)).limit(1000).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["ID", "Camera", "WorkerTrackID", "Violation", "RiskLevel", "RiskScore", "Status", "Demo", "Timestamp", "Explanation"]
    )
    for r in rows:
        writer.writerow(
            [
                r.id,
                r.camera_id,
                r.worker_track_id,
                r.violation_type,
                r.risk_level,
                r.risk_score,
                r.status,
                r.is_demo,
                r.created_at.isoformat(),
                r.explanation,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=safezone_incidents.csv"},
    )


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: str, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _to_incident_out(inc)


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: str,
    payload: IncidentUpdate,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    inc.status = payload.status
    inc.reviewer_notes = payload.reviewer_notes
    db.commit()
    db.refresh(inc)
    return _to_incident_out(inc)


@router.get("/{incident_id}/evidence")
def get_incident_evidence(
    incident_id: str,
    kind: str = Query(default="image", pattern="^(image|video)$"),
    db: Session = Depends(get_db),
    _: UserContext = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    filename = inc.evidence_image_path if kind == "image" else inc.evidence_video_path
    if not filename:
        raise HTTPException(status_code=404, detail=f"No {kind} evidence available")
    path = resolve_evidence_path(filename)
    if not path:
        raise HTTPException(status_code=404, detail="Evidence file not found on disk")
    media_type = "image/jpeg" if kind == "image" else "video/mp4"
    return FileResponse(path, media_type=media_type)
