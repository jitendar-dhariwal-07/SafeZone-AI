from app.vision.near_miss_radar import NearMissRadar, RiskWeights
from app.vision.types import BoundingBox, TrackedWorker, VehicleObject
from app.vision.verifier import IncidentVerifier
from app.vision.zones import ZoneMonitor


def test_zone_entry_and_exit_detection():
    monitor = ZoneMonitor()
    zones = [
        {
            "id": "z1",
            "name": "Machinery Zone",
            "severity": "HIGH",
            "is_restricted": True,
            "is_hazardous": True,
            "required_ppe": ["helmet", "vest"],
            "polygon": [[0.5, 0.5], [1.0, 0.5], [1.0, 1.0], [0.5, 1.0]],
        }
    ]
    w_inside = TrackedWorker(track_id=1, bbox=BoundingBox(400, 200, 460, 320), confidence=0.9)
    transitions_in, wz_in = monitor.evaluate("cam1", [w_inside], zones, 640, 360)
    assert len(transitions_in) == 1
    assert transitions_in[0].event == "enter"
    assert len(wz_in[1]) == 1

    w_outside = TrackedWorker(track_id=1, bbox=BoundingBox(40, 40, 90, 140), confidence=0.9)
    transitions_out, wz_out = monitor.evaluate("cam1", [w_outside], zones, 640, 360)
    assert len(transitions_out) == 1
    assert transitions_out[0].event == "exit"
    assert len(wz_out[1]) == 0


def test_near_miss_radar_scoring_and_proximity():
    radar = NearMissRadar(RiskWeights())
    worker = TrackedWorker(
        track_id=7,
        bbox=BoundingBox(350, 160, 400, 280),
        confidence=0.92,
        has_helmet=False,
        has_vest=True,
    )
    forklift = VehicleObject(track_id=1, label="forklift", bbox=BoundingBox(410, 190, 500, 270), confidence=0.9)
    zones = [{"id": "z1", "name": "CNC Zone", "severity": "HIGH", "is_restricted": True, "is_hazardous": True, "required_ppe": ["helmet", "vest"]}]

    # Frame 1: proximity history has 1 sample (no single-frame false alarm for proximity)
    a1 = radar.assess_worker(worker, [forklift], zones)
    assert "missing_helmet" in a1.breakdown
    assert "restricted_zone" in a1.breakdown
    assert "vehicle_proximity" not in a1.breakdown

    # Frame 2: proximity temporally confirmed -> HIGH risk
    a2 = radar.assess_worker(worker, [forklift], zones)
    assert "vehicle_proximity" in a2.breakdown
    assert a2.risk_level == "HIGH"
    assert a2.risk_score >= 65.0
    assert "Worker ID #07" in a2.explanation


def test_incident_verifier_and_cooldown():
    radar = NearMissRadar()
    verifier = IncidentVerifier(verification_frames=3, cooldown_seconds=60)
    worker = TrackedWorker(track_id=3, bbox=BoundingBox(100, 100, 150, 220), confidence=0.9, has_helmet=False, has_vest=False)

    a = radar.assess_worker(worker, [], [])
    assert verifier.evaluate("cam1", a).stage == "detection"
    assert verifier.evaluate("cam1", a).stage == "suspected"
    assert verifier.evaluate("cam1", a).stage == "confirmed"

    # Next frames within cooldown must not create duplicate confirmed incidents
    for _ in range(3):
        res = verifier.evaluate("cam1", a)
        assert res.stage in ("detection", "suspected")
