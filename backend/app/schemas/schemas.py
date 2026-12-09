from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class CameraCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    source_type: str = Field(pattern="^(webcam|rtsp|video|demo)$")
    source_uri: str = Field(min_length=1, max_length=512)
    location: str = ""
    is_active: bool = True


class CameraOut(BaseModel):
    id: str
    name: str
    source_type: str
    source_uri: str
    location: str
    is_active: bool
    status: str
    fps: float
    latency_ms: float
    created_at: datetime

    model_config = {"from_attributes": True}


class ZoneCreate(BaseModel):
    camera_id: str
    name: str = Field(min_length=1, max_length=120)
    severity: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH)$")
    is_restricted: bool = True
    is_hazardous: bool = False
    required_ppe: List[str] = Field(default_factory=lambda: ["helmet", "vest"])
    polygon: List[List[float]] = Field(min_length=3)


class ZoneUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    severity: Optional[str] = Field(default=None, pattern="^(LOW|MEDIUM|HIGH)$")
    is_restricted: Optional[bool] = None
    is_hazardous: Optional[bool] = None
    required_ppe: Optional[List[str]] = None
    polygon: Optional[List[List[float]]] = None


class ZoneOut(BaseModel):
    id: str
    camera_id: str
    name: str
    severity: str
    is_restricted: bool
    is_hazardous: bool
    required_ppe: List[str]
    polygon: List[List[float]]
    created_at: datetime


class MonitoringControlRequest(BaseModel):
    camera_id: Optional[str] = None


class IncidentUpdate(BaseModel):
    status: str = Field(pattern="^(New|Under Review|Resolved|False Positive)$")
    reviewer_notes: str = ""


class IncidentOut(BaseModel):
    id: str
    camera_id: str
    zone_id: Optional[str]
    worker_track_id: Optional[int]
    violation_type: str
    risk_level: str
    risk_score: float
    confidence: float
    explanation: str
    risk_breakdown: Dict[str, float]
    recommended_action: str
    has_evidence_image: bool
    has_evidence_video: bool
    status: str
    is_demo: bool
    reviewer_notes: str
    created_at: datetime
    updated_at: datetime


class SettingsUpdate(BaseModel):
    vision_mode: Optional[str] = Field(default=None, pattern="^(auto|yolo|onnx|demo)$")
    ppe_model_path: Optional[str] = None
    confidence_threshold: Optional[float] = Field(default=None, ge=0.1, le=0.95)
    frame_skip: Optional[int] = Field(default=None, ge=1, le=10)
    verification_frames: Optional[int] = Field(default=None, ge=1, le=20)
    alert_cooldown_seconds: Optional[int] = Field(default=None, ge=1, le=300)
    evidence_retention_days: Optional[int] = Field(default=None, ge=1, le=365)
    blur_faces_in_evidence: Optional[bool] = None
    risk_weight_missing_helmet: Optional[float] = Field(default=None, ge=0, le=100)
    risk_weight_missing_vest: Optional[float] = Field(default=None, ge=0, le=100)
    risk_weight_restricted_zone: Optional[float] = Field(default=None, ge=0, le=100)
    risk_weight_vehicle_proximity: Optional[float] = Field(default=None, ge=0, le=100)
    risk_weight_repeat_violation: Optional[float] = Field(default=None, ge=0, le=100)
    proximity_warning_px: Optional[float] = Field(default=None, ge=20, le=500)
    extra: Optional[Dict[str, Any]] = None
