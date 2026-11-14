from datetime import datetime, date, time
from typing import Optional, List, Any
from pydantic import BaseModel, Field

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str
    centre_id: Optional[int] = None
    farmer_id: Optional[int] = None

class OTPRequest(BaseModel):
    phone: str

class OTPVerify(BaseModel):
    phone: str
    otp: str
    name: Optional[str] = None
    state: Optional[str] = "Madhya Pradesh"
    district: Optional[str] = "Indore"

class StaffLogin(BaseModel):
    username: str
    password: str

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
    class Config:
        from_attributes = True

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
    class Config:
        from_attributes = True

class SlotCapacityUpdate(BaseModel):
    total_capacity: int

# Booking schemas
class BookingCreate(BaseModel):
    phone: str
    farmer_name: str
    centre_id: int
    slot_id: int
    crop: str
    quantity_quintals: float
    state: Optional[str] = "Madhya Pradesh"
    district: Optional[str] = "Indore"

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
    to_status: str
    note: Optional[str] = None
    is_manual: bool = False
    manual_reason: Optional[str] = None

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
    class Config:
        from_attributes = True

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
    class Config:
        from_attributes = True

# Grievance
class GrievanceCreate(BaseModel):
    farmer_name: str
    phone: str
    centre_id: Optional[int] = None
    token_number: Optional[str] = None
    category: str
    description: str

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
