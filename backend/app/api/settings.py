from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.security import UserContext, require_admin
from app.database.session import get_db
from app.schemas.schemas import SettingsUpdate
from app.services.evidence_service import cleanup_expired_evidence
from app.services.monitor_service import orchestrator
from app.services.settings_service import get_runtime_settings, update_runtime_settings

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
def read_settings(db: Session = Depends(get_db)):
    return get_runtime_settings(db)


@router.put("")
def write_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    _: UserContext = Depends(require_admin),
):
    data = payload.model_dump(exclude_none=True)
    extra = data.pop("extra", None)
    if extra:
        data.update(extra)
    updated = update_runtime_settings(db, data)
    orchestrator.reload_detector()
    if "evidence_retention_days" in data:
        cleanup_expired_evidence(int(data["evidence_retention_days"]))
    return updated
