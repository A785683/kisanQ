import re
from datetime import date, datetime, time
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.config import settings


def _clean_phone(value: str) -> str:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str
    centre_id: Optional[int] = None
    farmer_id: Optional[int] = None


class OTPRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    purpose: Optional[str] = Field(default=None, pattern="^(login|signup|phone_change)$")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned


class FarmerRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    state: str = Field(..., min_length=2, max_length=60)
    district: str = Field(..., min_length=2, max_length=60)
    tehsil: str = Field(..., min_length=2, max_length=60)
    village: str = Field(..., min_length=2, max_length=80)
    pin_code: str = Field(..., min_length=6, max_length=10)
    language_pref: str = Field(default="hi", pattern="^(hi|en)$")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("name", "state", "district", "tehsil", "village")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        cleaned = " ".join((v or "").split())
        if len(cleaned) < 2:
            raise ValueError("Field must be at least 2 characters.")
        return cleaned

    @field_validator("pin_code")
    @classmethod
    def validate_pin(cls, v: str) -> str:
        digits = "".join(ch for ch in str(v or "") if ch.isdigit())
        if len(digits) != 6:
            raise ValueError("PIN code must be 6 digits.")
        return digits


class PhoneChangeRequest(BaseModel):
    new_phone: str = Field(..., min_length=10, max_length=20)

    @field_validator("new_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned


class PhoneChangeVerify(BaseModel):
    new_phone: str = Field(..., min_length=10, max_length=20)
    otp: str = Field(..., min_length=4, max_length=8)

    @field_validator("new_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, v: str) -> str:
        otp = "".join(ch for ch in (v or "") if ch.isdigit())
        if len(otp) < 4:
            raise ValueError("Invalid OTP format.")
        return otp


class OTPVerify(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    otp: str = Field(..., min_length=4, max_length=8)
    name: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default="Madhya Pradesh", max_length=60)
    district: Optional[str] = Field(default="Indore", max_length=60)
    tehsil: Optional[str] = Field(default=None, max_length=60)
    village: Optional[str] = Field(default=None, max_length=80)
    pin_code: Optional[str] = Field(default=None, max_length=10)
    language_pref: Optional[str] = Field(default=None, pattern="^(hi|en)$")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, v: str) -> str:
        otp = "".join(ch for ch in (v or "") if ch.isdigit())
        if len(otp) < 4:
            raise ValueError("Invalid OTP format.")
        return otp

    @field_validator("pin_code")
    @classmethod
    def validate_pin(cls, v: Optional[str]) -> Optional[str]:
        if v is None or str(v).strip() == "":
            return v
        digits = "".join(ch for ch in str(v) if ch.isdigit())
        if len(digits) != 6:
            raise ValueError("PIN code must be 6 digits.")
        return digits


class StaffLogin(BaseModel):
    username: str = Field(..., min_length=1, max_length=60)
    password: str = Field(..., min_length=1, max_length=128)


class StaffUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=60, pattern="^[a-zA-Z0-9_.-]+$")
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    role: str = Field(default="staff", pattern="^(staff|admin)$")
    centre_id: Optional[int] = Field(default=None, gt=0)


class FarmerProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    state: Optional[str] = Field(default=None, max_length=60)
    district: Optional[str] = Field(default=None, max_length=60)
    tehsil: Optional[str] = Field(default=None, max_length=60)
    village: Optional[str] = Field(default=None, max_length=80)
    pin_code: Optional[str] = Field(default=None, max_length=10)
    language_pref: Optional[str] = Field(default=None, pattern="^(hi|en)$")

    @field_validator("pin_code")
    @classmethod
    def validate_pin(cls, v: Optional[str]) -> Optional[str]:
        if v is None or str(v).strip() == "":
            return v
        digits = "".join(ch for ch in str(v) if ch.isdigit())
        if len(digits) != 6:
            raise ValueError("PIN code must be 6 digits.")
        return digits


class FarmerProfileResponse(BaseModel):
    id: int
    name: str
    phone_masked: str
    state: str
    district: str
    tehsil: Optional[str] = None
    village: Optional[str] = None
    pin_code: Optional[str] = None
    language_pref: str
    last_login_at: Optional[datetime] = None
    profile_completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# Centre schemas
class CentreBase(BaseModel):
    code: str
    name_en: str
    name_hi: str
    state: str
    district: str
    address: Optional[str] = None
    operating_hours: str
    crops_accepted: str
    is_active: bool = True


class CentreResponse(CentreBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Slot schemas
class SlotBase(BaseModel):
    centre_id: int
    date: date
    start_time: time
    end_time: time
    total_capacity: int = 10
    booked_count: int = 0


class SlotResponse(SlotBase):
    id: int
    available_capacity: int
    is_full: bool
    version: int

    model_config = ConfigDict(from_attributes=True)


class SlotCapacityUpdate(BaseModel):
    total_capacity: int = Field(..., ge=1, le=500)


# Booking schemas
class BookingCreate(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    farmer_name: str = Field(..., min_length=1, max_length=100)
    centre_id: int = Field(..., gt=0)
    slot_id: int = Field(..., gt=0)
    crop: str = Field(..., min_length=1, max_length=60)
    quantity_quintals: float = Field(..., gt=0)
    state: Optional[str] = Field(default="Madhya Pradesh", max_length=60)
    district: Optional[str] = Field(default="Indore", max_length=60)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return cleaned

    @field_validator("farmer_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        name = " ".join((v or "").split())
        if not name:
            raise ValueError("Farmer name is required.")
        return name

    @field_validator("crop")
    @classmethod
    def validate_crop(cls, v: str) -> str:
        crop = " ".join((v or "").split())
        if not crop:
            raise ValueError("Crop is required.")
        return crop

    @field_validator("quantity_quintals")
    @classmethod
    def validate_qty(cls, v: float) -> float:
        if v < settings.BOOKING_MIN_QUANTITY_QUINTALS or v > settings.BOOKING_MAX_QUANTITY_QUINTALS:
            raise ValueError(
                f"Quantity must be between {settings.BOOKING_MIN_QUANTITY_QUINTALS} and {settings.BOOKING_MAX_QUANTITY_QUINTALS} quintals."
            )
        return round(float(v), 2)


class BookingResponse(BaseModel):
    id: int
    token_number: str
    booking_code: str
    crop: str
    quantity_quintals: float
    status: str
    eta_minutes: float
    centre_name_en: str
    centre_name_hi: str
    centre_code: str
    slot_date: str
    slot_time: str
    farmer_name: str
    phone_masked: str
    created_at: datetime
    updated_at: datetime


# Status Event schemas
class StatusTransitionRequest(BaseModel):
    to_status: str = Field(..., min_length=1)
    note: Optional[str] = Field(default=None, max_length=500)
    is_manual: bool = False
    manual_reason: Optional[str] = Field(default=None, max_length=500)


class StatusEventResponse(BaseModel):
    id: int
    booking_id: int
    from_status: Optional[str]
    to_status: str
    note: Optional[str]
    is_manual: bool
    manual_reason: Optional[str]
    updated_by: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# Queue Item
class QueueItemResponse(BaseModel):
    booking_id: int
    token_number: str
    farmer_name: str
    crop: str
    quantity_quintals: float
    status: str
    tokens_ahead: int
    eta_minutes: float
    slot_time: str
    arrived_at: Optional[datetime] = None


# SMS / IVR Simulator schemas
class InboundSMS(BaseModel):
    from_phone: str
    message: str

    @field_validator("from_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Invalid phone number.")
        return cleaned


class InboundIVR(BaseModel):
    from_phone: str
    key_pressed: str
    session_data: Optional[dict] = None


class CommsMessageResponse(BaseModel):
    id: int
    phone: str
    channel: str
    direction: str
    content: str
    status: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# Grievance
class GrievanceCreate(BaseModel):
    farmer_name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    centre_id: Optional[int] = None
    token_number: Optional[str] = Field(default=None, max_length=30)
    category: str = Field(..., min_length=1, max_length=60)
    description: str = Field(..., min_length=1, max_length=2000)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = _clean_phone(v)
        if len(cleaned) != 10:
            raise ValueError("Invalid phone number.")
        return cleaned


class GrievanceResponse(BaseModel):
    ticket_id: str
    status: str
    message: str
    created_at: datetime


# Admin KPIs
class DashboardKPIs(BaseModel):
    total_centres: int
    active_districts: int
    slots_today_available: int
    slots_today_booked: int
    queue_waiting: int
    queue_being_served: int
    procured_today_quintals: float
    procured_today_farmers: int
    average_wait_time_minutes: float
    slot_utilisation_percent: float
    no_show_rate_percent: float
    sms_alerts_sent: int
    centres_breakdown: List[dict]
