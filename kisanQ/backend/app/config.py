import os
from pathlib import Path
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_DEFAULT_SQLITE_URL = f"sqlite+aiosqlite:///{(_PROJECT_ROOT / 'kisanq.db').as_posix()}"
_DEFAULT_DEV_SECRET_KEY = "kisanq-hackathon-2026-super-secret-jwt-key-987654321"
_DEFAULT_DEV_PHONE_KEY = "bW9jay1rZXktZm9yLXBob25lLWVuY3J5cHRpb24tMTI="


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "KisanQ (किसानQ)"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # Secret Key for JWT & Encryption
    SECRET_KEY: str = _DEFAULT_DEV_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # 32-byte url-safe base64 key or hex for AES phone encryption
    PHONE_ENCRYPTION_KEY: str = _DEFAULT_DEV_PHONE_KEY

    # Database / cache
    DATABASE_URL: str = _DEFAULT_SQLITE_URL
    REDIS_URL: str = "redis://localhost:6379/0"

    # Queue / ETA
    EWMA_ALPHA: float = 0.3
    DEFAULT_SERVICE_TIME_MINUTES: float = 18.0
    ETA_SMS_THRESHOLD_MINUTES: float = 60.0

    # Comms mode: 'mock' (dev/test simulator), 'webhook' (HTTP SMS gateway), or 'twilio'
    COMMS_PROVIDER: str = "mock"
    SMS_WEBHOOK_URL: str = ""
    SMS_API_KEY: str = ""
    SMS_SENDER_ID: str = "KISANQ"
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""

    # Phase 2A - slot generation / booking rules
    SLOT_GENERATION_DAYS: int = 14
    SLOT_DEFAULT_CAPACITY: int = 12
    BOOKING_MAX_QUANTITY_QUINTALS: float = 150.0
    BOOKING_MIN_QUANTITY_QUINTALS: float = 0.1
    ENFORCE_DAILY_BOOKING_LIMIT: bool = True
    ALLOW_LEGACY_TOKEN_CANCEL: bool = True
    ALLOW_LEGACY_TOKEN_TRACK: bool = True
    TRACK_RATE_LIMIT_PER_MINUTE: int = 30

    # Phase 2A - OTP/auth
    OTP_LENGTH: int = 6
    OTP_TTL_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    OTP_REQUEST_RATE_LIMIT_PER_HOUR: int = 10
    OTP_VERIFY_RATE_LIMIT_PER_HOUR: int = 20
    DEMO_FIXED_OTP: bool = False
    EXPOSE_DEBUG_OTP: bool = False
    DEMO_FIXED_OTP_VALUE: str = "2026"

    # Phase 2A - startup behavior
    AUTO_CREATE_SCHEMA: bool = True
    AUTO_SEED_ON_STARTUP: bool = False
    SEED_ADMIN_PASSWORD: str = ""
    SEED_STAFF_PASSWORD: str = ""

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        env = (self.ENVIRONMENT or "development").lower()
        if env == "production":
            if not self.SECRET_KEY or self.SECRET_KEY == _DEFAULT_DEV_SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("Unsafe SECRET_KEY in production environment.")
            if not self.PHONE_ENCRYPTION_KEY or self.PHONE_ENCRYPTION_KEY == _DEFAULT_DEV_PHONE_KEY:
                raise ValueError("Unsafe PHONE_ENCRYPTION_KEY in production environment.")
            if self.EXPOSE_DEBUG_OTP:
                raise ValueError("EXPOSE_DEBUG_OTP must be false in production.")
            if self.DEMO_FIXED_OTP:
                raise ValueError("DEMO_FIXED_OTP must be false in production.")
            if (self.COMMS_PROVIDER or "").lower() == "webhook" and not self.SMS_WEBHOOK_URL:
                raise ValueError("SMS_WEBHOOK_URL is required when COMMS_PROVIDER=webhook in production.")
            if (self.COMMS_PROVIDER or "").lower() == "twilio" and not (self.TWILIO_ACCOUNT_SID and self.TWILIO_AUTH_TOKEN and self.TWILIO_FROM_NUMBER):
                raise ValueError("TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_FROM_NUMBER are required when COMMS_PROVIDER=twilio.")
        if self.SLOT_GENERATION_DAYS < 1:
            raise ValueError("SLOT_GENERATION_DAYS must be >= 1")
        if self.OTP_LENGTH < 4 or self.OTP_LENGTH > 8:
            raise ValueError("OTP_LENGTH must be between 4 and 8")
        return self


settings = Settings()
