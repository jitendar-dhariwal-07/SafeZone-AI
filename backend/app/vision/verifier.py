from dataclasses import dataclass
import time
from typing import Dict, Optional, Tuple
from app.vision.near_miss_radar import RiskAssessment


@dataclass
class VerificationResult:
    stage: str  # "none" | "detection" | "suspected" | "confirmed"
    assessment: RiskAssessment


class IncidentVerifier:
    """Multi-frame incident verification & cooldown manager.

    Distinguishes between:
    - detection: single-frame violation observed
    - suspected: violation persisting below verification frame threshold
    - confirmed: verified across N frames and outside cooldown window
    """

    def __init__(self, verification_frames: int = 3, cooldown_seconds: int = 20) -> None:
        self.verification_frames = max(1, verification_frames)
        self.cooldown_seconds = max(1, cooldown_seconds)
        self._suspected_counts: Dict[Tuple[str, int], int] = {}
        self._last_confirmed_at: Dict[Tuple[str, int], float] = {}

    def evaluate(self, camera_id: str, assessment: RiskAssessment) -> VerificationResult:
        key = (camera_id, assessment.track_id)
        if not assessment.violations:
            self._suspected_counts[key] = 0
            return VerificationResult(stage="none", assessment=assessment)

        count = self._suspected_counts.get(key, 0) + 1
        self._suspected_counts[key] = count

        if count == 1 and self.verification_frames > 1:
            return VerificationResult(stage="detection", assessment=assessment)

        if count < self.verification_frames:
            return VerificationResult(stage="suspected", assessment=assessment)

        now = time.monotonic()
        last_ts: Optional[float] = self._last_confirmed_at.get(key)
        if last_ts is not None and (now - last_ts) < self.cooldown_seconds:
            return VerificationResult(stage="suspected", assessment=assessment)

        self._last_confirmed_at[key] = now
        self._suspected_counts[key] = 0
        return VerificationResult(stage="confirmed", assessment=assessment)
