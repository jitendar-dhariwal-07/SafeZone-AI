from collections import Counter, defaultdict
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.entities import Camera, Incident, WorkerSession, Zone
from app.services.monitor_service import orchestrator

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def analytics_overview(db: Session = Depends(get_db)):
    cameras = db.query(Camera).all()
    incidents = db.query(Incident).all()
    sessions = db.query(WorkerSession).all()

    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.date().isoformat()
    incidents_today = sum(
        1 for i in incidents if i.created_at and i.created_at.date().isoformat() == today_str
    )
    high_risk_count = sum(1 for i in incidents if i.risk_level == "HIGH")

    status = orchestrator.get_status()
    active_cams = status["active_count"]
    cam_metrics = list(status["cameras"].values())
    avg_fps = round(sum(float(c.get("fps", 0.0)) for c in cam_metrics) / len(cam_metrics), 1) if cam_metrics else 0.0
    live_workers = sum(int(c.get("active_workers", 0)) for c in cam_metrics)
    live_compliance = (
        round(sum(float(c.get("compliance_rate", 100.0)) for c in cam_metrics) / len(cam_metrics), 1)
        if cam_metrics
        else (100.0 if not incidents else max(0.0, round(100.0 - min(45.0, len(incidents) * 3.0), 1)))
    )

    total_workers_detected = live_workers if live_workers > 0 else len(sessions)

    risk_counts = Counter(i.risk_level for i in incidents)
    return {
        "total_workers_detected": total_workers_detected,
        "total_incidents_today": incidents_today,
        "total_incidents": len(incidents),
        "ppe_compliance_percentage": live_compliance,
        "high_risk_incidents": high_risk_count,
        "active_cameras": active_cams,
        "total_cameras": len(cameras),
        "system_fps": avg_fps,
        "risk_distribution": [
            {"name": "LOW", "value": risk_counts.get("LOW", 0)},
            {"name": "MEDIUM", "value": risk_counts.get("MEDIUM", 0)},
            {"name": "HIGH", "value": risk_counts.get("HIGH", 0)},
        ],
    }


@router.get("/trends")
def analytics_trends(db: Session = Depends(get_db)):
    incidents = db.query(Incident).order_by(Incident.created_at.asc()).all()
    by_day = defaultdict(lambda: {"date": "", "total": 0, "high": 0, "medium": 0, "low": 0})
    for inc in incidents:
        day = inc.created_at.date().isoformat()
        bucket = by_day[day]
        bucket["date"] = day
        bucket["total"] += 1
        bucket[inc.risk_level.lower()] += 1
    return list(by_day.values())


@router.get("/violations")
def analytics_violations(db: Session = Depends(get_db)):
    incidents = db.query(Incident).all()
    zones = {z.id: z.name for z in db.query(Zone).all()}
    cameras = db.query(Camera).all()

    violation_counts = Counter(i.violation_type for i in incidents)
    zone_counts = Counter(zones.get(i.zone_id, "Unzoned Area") for i in incidents)
    repeat_workers = Counter(i.worker_track_id for i in incidents if i.worker_track_id is not None)

    return {
        "by_violation_type": [{"name": k, "count": v} for k, v in violation_counts.most_common(10)],
        "by_zone": [{"name": k, "count": v} for k, v in zone_counts.most_common(10)],
        "repeat_offenders": [
            {"worker_track_id": tid, "incidents": cnt}
            for tid, cnt in repeat_workers.most_common(10)
            if cnt > 1
        ],
        "camera_performance": [
            {
                "camera_id": c.id,
                "name": c.name,
                "status": c.status,
                "fps": c.fps,
                "latency_ms": c.latency_ms,
                "incidents": sum(1 for i in incidents if i.camera_id == c.id),
            }
            for c in cameras
        ],
    }
