from collections import deque
from dataclasses import dataclass, field
import math
from typing import Any, Deque, Dict, List, Optional
from app.vision.types import TrackedWorker, VehicleObject


@dataclass
class RiskWeights:
    missing_helmet: float = 25.0
    missing_vest: float = 20.0
    restricted_zone: float = 30.0
    vehicle_proximity: float = 35.0
    repeat_violation: float = 15.0
    proximity_warning_px: float = 140.0


@dataclass
class RiskAssessment:
    track_id: int
    risk_level: str  # LOW | MEDIUM | HIGH
    risk_score: float
    violations: List[str]
    breakdown: Dict[str, float]
    explanation: str
    recommended_action: str
    zone_id: Optional[str] = None
    confidence: float = 0.0


class NearMissRadar:
    """Context-Aware Risk Intelligence Engine.

    Combines PPE compliance, restricted/hazardous zone occupancy, violation duration,
    repeat offenses, and temporally smoothed image-space worker-vehicle proximity.
    Note: Image-space pixel distance is a visual heuristic and not calibrated physical distance.
    """

    def __init__(self, weights: Optional[RiskWeights] = None) -> None:
        self.weights = weights or RiskWeights()
        self._proximity_history: Dict[int, Deque[float]] = {}
        self._violation_streak: Dict[int, int] = {}
        self._repeat_counts: Dict[int, int] = {}

    def assess_worker(
        self,
        worker: TrackedWorker,
        vehicles: List[VehicleObject],
        worker_zones: List[Dict[str, Any]],
    ) -> RiskAssessment:
        breakdown: Dict[str, float] = {}
        violations: List[str] = []
        primary_zone_id: Optional[str] = None

        # 1. PPE compliance checks (respecting zone-specific requirements if inside a zone)
        required_ppe = {"helmet", "vest"}
        for z in worker_zones:
            for item in z.get("required_ppe", []):
                required_ppe.add(item)

        if "helmet" in required_ppe and worker.has_helmet is False:
            breakdown["missing_helmet"] = self.weights.missing_helmet
            violations.append("Missing safety helmet")

        if "vest" in required_ppe and worker.has_vest is False:
            breakdown["missing_vest"] = self.weights.missing_vest
            violations.append("Missing high-visibility vest")

        # 2. Restricted / hazardous zone occupancy
        if worker_zones:
            highest_zone = max(
                worker_zones,
                key=lambda z: {"LOW": 1, "MEDIUM": 2, "HIGH": 3}.get(z.get("severity", "MEDIUM"), 2),
            )
            primary_zone_id = highest_zone["id"]
            if highest_zone.get("is_restricted") or highest_zone.get("is_hazardous"):
                sev_mult = {"LOW": 0.6, "MEDIUM": 1.0, "HIGH": 1.25}.get(
                    highest_zone.get("severity", "MEDIUM"), 1.0
                )
                pts = round(self.weights.restricted_zone * sev_mult, 1)
                breakdown["restricted_zone"] = pts
                violations.append(f"Entered restricted zone ({highest_zone['name']})")

        # 3. Temporally smoothed image-space worker-vehicle proximity
        min_px: Optional[float] = None
        if vehicles:
            wx, wy = worker.bbox.center
            min_px = min(
                math.hypot(wx - v.bbox.center[0], wy - v.bbox.center[1])
                for v in vehicles
            )
            hist = self._proximity_history.setdefault(worker.track_id, deque(maxlen=4))
            hist.append(min_px)
            avg_px = sum(hist) / len(hist)
            worker.nearest_vehicle_px = round(avg_px, 1)

            # Require at least 2 frames of proximity to avoid single-frame false alarms
            if len(hist) >= 2 and avg_px <= self.weights.proximity_warning_px:
                closeness = max(0.35, 1.0 - (avg_px / max(1.0, self.weights.proximity_warning_px)))
                pts = round(self.weights.vehicle_proximity * (0.65 + 0.35 * closeness), 1)
                breakdown["vehicle_proximity"] = pts
                violations.append(f"Near moving vehicle/machinery ({avg_px:.0f}px image-space)")
        else:
            worker.nearest_vehicle_px = None

        # 4. Violation duration & repeat escalation
        if violations:
            streak = self._violation_streak.get(worker.track_id, 0) + 1
            self._violation_streak[worker.track_id] = streak
            if streak >= 5:
                breakdown["sustained_duration"] = 10.0
            if len(violations) >= 2:
                breakdown["simultaneous_violations"] = 10.0
            repeats = self._repeat_counts.get(worker.track_id, 0)
            if repeats >= 1:
                breakdown["repeat_violation"] = self.weights.repeat_violation
        else:
            self._violation_streak[worker.track_id] = 0

        score = round(min(100.0, sum(breakdown.values())), 1)
        if score >= 65.0:
            risk_level = "HIGH"
            action = "Immediate safety inspection & operator alert"
        elif score >= 35.0:
            risk_level = "MEDIUM"
            action = "Supervisor review & verbal PPE/zone warning"
        else:
            risk_level = "LOW"
            action = "Log observation & monitor compliance"

        worker.risk_level = risk_level
        worker.risk_score = score
        worker.active_violations = violations

        if violations:
            explanation = (
                f"Worker ID #{worker.track_id:02d}: "
                + "; ".join(violations)
                + f". Weighted context score: {score:.1f}/100 ({risk_level})."
            )
        else:
            explanation = f"Worker ID #{worker.track_id:02d} is compliant with no active hazards."

        return RiskAssessment(
            track_id=worker.track_id,
            risk_level=risk_level,
            risk_score=score,
            violations=violations,
            breakdown=breakdown,
            explanation=explanation,
            recommended_action=action,
            zone_id=primary_zone_id,
            confidence=worker.confidence,
        )

    def record_confirmed_incident(self, track_id: int) -> None:
        self._repeat_counts[track_id] = self._repeat_counts.get(track_id, 0) + 1
