from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SafeZone AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-this-to-a-strong-random-secret-key-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "safezone-admin"
    VIEWER_USERNAME: str = "viewer"
    VIEWER_PASSWORD: str = "safezone-viewer"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = ""
    SQLITE_PATH: str = "./safezone.db"

    VISION_MODE: str = "auto"  # auto | yolo | onnx | demo
    PPE_MODEL_PATH: str = "./models/ppe_yolov8n.pt"
    FALLBACK_PERSON_MODEL_PATH: str = "./models/yolov8n.pt"
    CONFIDENCE_THRESHOLD: float = 0.45
    PROCESS_WIDTH: int = 640
    PROCESS_HEIGHT: int = 360
    FRAME_SKIP: int = 2
    TARGET_BUFFER_SECONDS: int = 6
    BLUR_FACES_IN_EVIDENCE: bool = True

    VERIFICATION_FRAMES: int = 3
    ALERT_COOLDOWN_SECONDS: int = 20
    EVIDENCE_RETENTION_DAYS: int = 14
    EVIDENCE_DIR: str = "./backend/evidence"
    MAX_UPLOAD_MB: int = 100

    RISK_WEIGHT_MISSING_HELMET: float = 25.0
    RISK_WEIGHT_MISSING_VEST: float = 20.0
    RISK_WEIGHT_RESTRICTED_ZONE: float = 30.0
    RISK_WEIGHT_VEHICLE_PROXIMITY: float = 35.0
    RISK_WEIGHT_REPEAT_VIOLATION: float = 15.0
    PROXIMITY_WARNING_PX: float = 140.0

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def resolved_database_url(self) -> str:
        if self.DATABASE_URL.strip():
            return self.DATABASE_URL.strip()
        sqlite_file = (BASE_DIR / self.SQLITE_PATH).resolve()
        return f"sqlite:///{sqlite_file.as_posix()}"

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.DATABASE_URL.strip())

    @property
    def resolved_evidence_dir(self) -> Path:
        p = (BASE_DIR / self.EVIDENCE_DIR).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def resolved_ppe_model_path(self) -> Path:
        return (BASE_DIR / self.PPE_MODEL_PATH).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
