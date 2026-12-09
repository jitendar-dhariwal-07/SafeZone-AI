import json
from sqlalchemy.orm import Session
from app.core.logging import logger
from app.database.session import Base, SessionLocal, engine
from app.models.entities import Camera, SafetyRule, Zone


def init_database(seed_demo: bool = True) -> None:
    """Create tables and optionally seed clearly labelled demo records."""
    Base.metadata.create_all(bind=engine)
    if not seed_demo:
        return

    db: Session = SessionLocal()
    try:
        if db.query(Camera).count() == 0:
            demo_cameras = [
                Camera(
                    id="cam-demo-01",
                    name="Assembly Bay A (Demo Feed)",
                    source_type="demo",
                    source_uri="demo://assembly-bay-a",
                    location="Factory Floor - North",
                    is_active=True,
                    status="offline",
                ),
                Camera(
                    id="cam-demo-02",
                    name="Forklift Corridor B (Demo Feed)",
                    source_type="demo",
                    source_uri="demo://forklift-corridor-b",
                    location="Warehouse Logistics",
                    is_active=True,
                    status="offline",
                ),
            ]
            db.add_all(demo_cameras)
            db.flush()

            demo_zones = [
                Zone(
                    id="zone-machinery-01",
                    camera_id="cam-demo-01",
                    name="CNC Machinery Perimeter",
                    severity="HIGH",
                    is_restricted=True,
                    is_hazardous=True,
                    required_ppe_json=json.dumps(["helmet", "vest"]),
                    polygon_json=json.dumps([[0.55, 0.35], [0.95, 0.35], [0.95, 0.92], [0.55, 0.92]]),
                ),
                Zone(
                    id="zone-forklift-01",
                    camera_id="cam-demo-02",
                    name="Active Forklift Lane",
                    severity="HIGH",
                    is_restricted=True,
                    is_hazardous=True,
                    required_ppe_json=json.dumps(["helmet", "vest"]),
                    polygon_json=json.dumps([[0.15, 0.45], [0.85, 0.45], [0.85, 0.95], [0.15, 0.95]]),
                ),
            ]
            db.add_all(demo_zones)

        if db.query(SafetyRule).count() == 0:
            rules = [
                SafetyRule(
                    id="rule-missing-helmet",
                    name="Mandatory Safety Helmet",
                    rule_type="missing_ppe",
                    description="Triggers when a tracked worker lacks a detected safety helmet.",
                    enabled=True,
                    severity="MEDIUM",
                    config_json=json.dumps({"ppe": "helmet"}),
                ),
                SafetyRule(
                    id="rule-missing-vest",
                    name="Mandatory High-Vis Vest",
                    rule_type="missing_ppe",
                    description="Triggers when a tracked worker lacks a detected high-visibility vest.",
                    enabled=True,
                    severity="LOW",
                    config_json=json.dumps({"ppe": "vest"}),
                ),
                SafetyRule(
                    id="rule-restricted-zone",
                    name="Restricted Zone Entry",
                    rule_type="restricted_zone",
                    description="Triggers when a worker enters a configured restricted or hazardous polygon.",
                    enabled=True,
                    severity="HIGH",
                    config_json="{}",
                ),
                SafetyRule(
                    id="rule-vehicle-proximity",
                    name="Worker-Vehicle Proximity",
                    rule_type="vehicle_proximity",
                    description="Triggers when a worker is within warning distance of a forklift or vehicle.",
                    enabled=True,
                    severity="HIGH",
                    config_json=json.dumps({"warning_px": 140}),
                ),
                SafetyRule(
                    id="rule-repeat-violation",
                    name="Repeated Violation Escalation",
                    rule_type="repeat_violation",
                    description="Escalates risk when the same tracking ID accumulates multiple violations.",
                    enabled=True,
                    severity="MEDIUM",
                    config_json=json.dumps({"threshold": 2}),
                ),
            ]
            db.add_all(rules)

        db.commit()
        logger.info("Database initialized successfully.")
    except Exception as exc:
        db.rollback()
        logger.error("Database initialization failed: %s", exc)
        raise
    finally:
        db.close()
