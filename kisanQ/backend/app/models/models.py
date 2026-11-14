from datetime import datetime, timezone
import enum
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, Time, 
    ForeignKey, Text, Enum as SQLEnum, Index
)
from sqlalchemy.orm import relationship
from backend.app.database import Base

class BookingStatus(str, enum.Enum):
    BOOKED = "BOOKED"
    ARRIVED = "ARRIVED"
    WEIGHED = "WEIGHED"
    QUALITY_CHECK = "QUALITY_CHECK"
    PROCURED = "PROCURED"
    PAYMENT = "PAYMENT"
    CANCELLED = "CANCELLED"

class UserRole(str, enum.Enum):
    FARMER = "farmer"
    STAFF = "staff"
    ADMIN = "admin"

class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    phone_encrypted = Column(String(255), nullable=False)
    phone_hash = Column(String(64), nullable=False, index=True)  # SHA-256 for fast lookup without decrypting
    phone_masked = Column(String(20), nullable=False)  # e.g., "XXXXXX9876"
    name = Column(String(100), nullable=False)
    state = Column(String(60), nullable=False)
    district = Column(String(60), nullable=False)
    language_pref = Column(String(10), default="hi")  # 'hi' or 'en'
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    bookings = relationship("Booking", back_populates="farmer")

class Centre(Base):
    __tablename__ = "centres"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, nullable=False, index=True)
    name_en = Column(String(150), nullable=False)
    name_hi = Column(String(150), nullable=False)
    state = Column(String(60), nullable=False, index=True)
    district = Column(String(60), nullable=False, index=True)
    address = Column(Text, nullable=True)
    operating_hours = Column(String(60), default="08:00 AM - 05:00 PM")
    crops_accepted = Column(String(255), default="Wheat,Paddy,Mustard,Gram,Soybean,Tur")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    slots = relationship("Slot", back_populates="centre")
    bookings = relationship("Booking", back_populates="centre")

class Slot(Base):
    __tablename__ = "slots"

    id = Column(Integer, primary_key=True, index=True)
    centre_id = Column(Integer, ForeignKey("centres.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    total_capacity = Column(Integer, default=10, nullable=False)
    booked_count = Column(Integer, default=0, nullable=False)
    version = Column(Integer, default=1)

    centre = relationship("Centre", back_populates="slots")
    bookings = relationship("Booking", back_populates="slot")

    __table_args__ = (
        Index("idx_slot_centre_date", "centre_id", "date"),
    )

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    token_number = Column(String(30), unique=True, nullable=False, index=True)
    booking_code = Column(String(16), unique=True, nullable=False, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    slot_id = Column(Integer, ForeignKey("slots.id"), nullable=False)
    centre_id = Column(Integer, ForeignKey("centres.id"), nullable=False)
    crop = Column(String(60), nullable=False)
    quantity_quintals = Column(Float, nullable=False)
    status = Column(SQLEnum(BookingStatus), default=BookingStatus.BOOKED, nullable=False, index=True)
    eta_minutes = Column(Float, default=0.0)
    eta_alert_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    farmer = relationship("Farmer", back_populates="bookings")
    slot = relationship("Slot", back_populates="bookings")
    centre = relationship("Centre", back_populates="bookings")
    status_events = relationship("StatusEvent", back_populates="booking", order_by="StatusEvent.timestamp.asc()")

class StatusEvent(Base):
    __tablename__ = "status_events"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, index=True)
    from_status = Column(String(30), nullable=True)
    to_status = Column(String(30), nullable=False)
    note = Column(Text, nullable=True)
    is_manual = Column(Boolean, default=False)
    manual_reason = Column(Text, nullable=True)
    updated_by = Column(String(100), default="system")
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    booking = relationship("Booking", back_populates="status_events")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(20), nullable=False, index=True)
    channel = Column(String(10), default="SMS")  # SMS, IVR
    direction = Column(String(10), default="OUTBOUND")  # OUTBOUND, INBOUND
    content = Column(Text, nullable=False)
    status = Column(String(20), default="SENT")  # SENT, DELIVERED, RECEIVED
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.STAFF, nullable=False)
    centre_id = Column(Integer, ForeignKey("centres.id"), nullable=True)
    full_name = Column(String(100), default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(60), default="anonymous")
    action = Column(String(100), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(String(50), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), default="127.0.0.1")
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
