import json
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.security import UserContext, require_admin
from app.database.session import get_db
from app.models.entities import Camera, Zone
from app.schemas.schemas import ZoneCreate, ZoneOut, ZoneUpdate

router = APIRouter(prefix="/api/zones", tags=["Zones"])


def _to_zone_out(z: Zone) -> ZoneOut:
    return ZoneOut(
        id=z.id,
        camera_id=z.camera_id,
        name=z.name,
        severity=z.severity,
        is_restricted=z.is_restricted,
        is_hazardous=z.is_hazardous,
        required_ppe=json.loads(z.required_ppe_json or "[]"),
        polygon=json.loads(z.polygon_json or "[]"),
        created_at=z.created_at,
    )


@router.get("", response_model=List[ZoneOut])
def list_zones(camera_id: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    q = db.query(Zone)
    if camera_id:
        q = q.filter(Zone.camera_id == camera_id)
    return [_to_zone_out(z) for z in q.order_by(Zone.created_at.desc()).all()]


@router.post("", response_model=ZoneOut, status_code=status.HTTP_201_CREATED)
def create_zone(
    payload: ZoneCreate,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    cam = db.query(Camera).filter(Camera.id == payload.camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    zone = Zone(
        id=f"zone-{uuid.uuid4().hex[:8]}",
        camera_id=payload.camera_id,
        name=payload.name,
        severity=payload.severity,
        is_restricted=payload.is_restricted,
        is_hazardous=payload.is_hazardous,
        required_ppe_json=json.dumps(payload.required_ppe),
        polygon_json=json.dumps(payload.polygon),
    )
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return _to_zone_out(zone)


@router.put("/{zone_id}", response_model=ZoneOut)
def update_zone(
    zone_id: str,
    payload: ZoneUpdate,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    if payload.name is not None:
        zone.name = payload.name
    if payload.severity is not None:
        zone.severity = payload.severity
    if payload.is_restricted is not None:
        zone.is_restricted = payload.is_restricted
    if payload.is_hazardous is not None:
        zone.is_hazardous = payload.is_hazardous
    if payload.required_ppe is not None:
        zone.required_ppe_json = json.dumps(payload.required_ppe)
    if payload.polygon is not None:
        zone.polygon_json = json.dumps(payload.polygon)

    db.commit()
    db.refresh(zone)
    return _to_zone_out(zone)


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_zone(
    zone_id: str,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    db.delete(zone)
    db.commit()
