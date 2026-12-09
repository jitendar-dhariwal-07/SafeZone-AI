import json
from typing import Any, Dict
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.entities import ApplicationSetting


def get_runtime_settings(db: Session) -> Dict[str, Any]:
    env = get_settings()
    defaults: Dict[str, Any] = {
        "vision_mode": env.VISION_MODE,
        "ppe_model_path": env.PPE_MODEL_PATH,
        "confidence_threshold": env.CONFIDENCE_THRESHOLD,
        "process_width": env.PROCESS_WIDTH,
        "process_height": env.PROCESS_HEIGHT,
        "frame_skip": env.FRAME_SKIP,
        "verification_frames": env.VERIFICATION_FRAMES,
        "alert_cooldown_seconds": env.ALERT_COOLDOWN_SECONDS,
        "evidence_retention_days": env.EVIDENCE_RETENTION_DAYS,
        "blur_faces_in_evidence": env.BLUR_FACES_IN_EVIDENCE,
        "risk_weight_missing_helmet": env.RISK_WEIGHT_MISSING_HELMET,
        "risk_weight_missing_vest": env.RISK_WEIGHT_MISSING_VEST,
        "risk_weight_restricted_zone": env.RISK_WEIGHT_RESTRICTED_ZONE,
        "risk_weight_vehicle_proximity": env.RISK_WEIGHT_VEHICLE_PROXIMITY,
        "risk_weight_repeat_violation": env.RISK_WEIGHT_REPEAT_VIOLATION,
        "proximity_warning_px": env.PROXIMITY_WARNING_PX,
        "database_mode": "supabase_postgres" if env.is_supabase_configured else "sqlite_local",
        "model_weights_present": env.resolved_ppe_model_path.exists(),
    }

    rows = db.query(ApplicationSetting).all()
    for row in rows:
        try:
            defaults[row.key] = json.loads(row.value_json)
        except Exception:
            pass
    return defaults


def update_runtime_settings(db: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
    for k, v in updates.items():
        if v is None or k in ("database_mode", "model_weights_present"):
            continue
        existing = db.query(ApplicationSetting).filter(ApplicationSetting.key == k).first()
        encoded = json.dumps(v)
        if existing:
            existing.value_json = encoded
        else:
            db.add(ApplicationSetting(key=k, value_json=encoded))
    db.commit()
    return get_runtime_settings(db)
