from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)

    @property
    def footpoint(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, self.y2)

    @property
    def area(self) -> float:
        return self.width * self.height

    def as_int_tuple(self) -> Tuple[int, int, int, int]:
        return (int(self.x1), int(self.y1), int(self.x2), int(self.y2))


@dataclass
class Detection:
    label: str  # person | helmet | no_helmet | vest | no_vest | forklift | machinery
    confidence: float
    bbox: BoundingBox


@dataclass
class TrackedWorker:
    track_id: int
    bbox: BoundingBox
    confidence: float
    has_helmet: Optional[bool] = None
    has_vest: Optional[bool] = None
    helmet_conf: float = 0.0
    vest_conf: float = 0.0
    zones_inside: List[str] = field(default_factory=list)
    nearest_vehicle_px: Optional[float] = None
    frames_seen: int = 1
    frames_missing: int = 0
    risk_level: str = "LOW"
    risk_score: float = 0.0
    active_violations: List[str] = field(default_factory=list)


@dataclass
class VehicleObject:
    track_id: int
    label: str
    bbox: BoundingBox
    confidence: float


@dataclass
class FrameTelemetry:
    camera_id: str
    fps: float
    inference_latency_ms: float
    resolution: str
    active_workers: int
    compliant_workers: int
    compliance_rate: float
    vision_mode: str
    is_demo: bool
    timestamp: str
    detections_summary: Dict[str, int] = field(default_factory=dict)
