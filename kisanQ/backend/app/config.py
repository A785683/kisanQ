import os
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings
from typing import Optional

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_DEFAULT_SQLITE_URL = f"sqlite+aiosqlite:///{(_PROJECT_ROOT / 'kisanq.db').as_posix()}"
_DEFAULT_DEV_SECRET_KEY = "kisanq-hackathon-2026-super-secret-jwt-key-987654321"
_DEFAULT_DEV_PHONE_KEY = "bW9jay1rZXktZm9yLXBob25lLWVuY3J5cHRpb24tMTI="

class Settings(BaseSettings):
    PROJECT_NAME: str = "KisanQ (किसानQ)"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Secret Key for JWT & Encryption
    SECRET_KEY: str = os.getenv("SECRET_KEY", _DEFAULT_DEV_SECRET_KEY)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # 32-byte url-safe base64 key or hex for AES phone encryption
    PHONE_ENCRYPTION_KEY: str = os.getenv("PHONE_ENCRYPTION_KEY", _DEFAULT_DEV_PHONE_KEY)

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT.lower() == "production":
            if not self.SECRET_KEY or self.SECRET_KEY == _DEFAULT_DEV_SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("Unsafe SECRET_KEY in production environment.")
            if not self.PHONE_ENCRYPTION_KEY or self.PHONE_ENCRYPTION_KEY == _DEFAULT_DEV_PHONE_KEY:
                raise ValueError("Unsafe PHONE_ENCRYPTION_KEY in production environment.")
        return self
    
    # Database URL
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        _DEFAULT_SQLITE_URL
    )
    
    # Redis URL
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # EWMA algorithm parameter
    EWMA_ALPHA: float = 0.3
    DEFAULT_SERVICE_TIME_MINUTES: float = 18.0
    ETA_SMS_THRESHOLD_MINUTES: float = 60.0
    
    # Comms mode: 'mock' (stored in DB & broadcast to simulator) or 'webhook'
    COMMS_PROVIDER: str = os.getenv("COMMS_PROVIDER", "mock")
    
    class Config:
        case_sensitive = True

settings = Settings()
