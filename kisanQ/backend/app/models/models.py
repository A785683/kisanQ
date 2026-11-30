import enum
from datetime import date, datetime, time, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Time,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import TypeDecorator

from backend.app.database import Base


class UTCDateTime(TypeDecorator):
    """Stores UTC datetimes as naive TIMESTAMP in PostgreSQL/SQLite and returns UTC-aware datetimes."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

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
    __table_args__ = (
        UniqueConstraint("phone_hash", name="uq_farmers_phone_hash"),
    )

    id = Column(Integer, primary_key=True, index=True)
    phone_encrypted = Column(String(255), nullable=False)
    phone_hash = Column(String(64), nullable=False, index=True)  # SHA-256 for fast lookup without decrypting
    phone_masked = Column(String(20), nullable=False)  # e.g., "XXXXXX9876"
    name = Column(String(100), nullable=False)
    state = Column(String(60), nullable=False)
    district = Column(String(60), nullable=False)
    tehsil = Column(String(60), nullable=True)
    village = Column(String(80), nullable=True)
    pin_code = Column(String(10), nullable=True)
    language_pref = Column(String(10), default="hi")  # 'hi' or 'en'
    last_login_at = Column(UTCDateTime, nullable=True)
    profile_completed_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))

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
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))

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
        UniqueConstraint("centre_id", "date", "start_time", name="uq_slots_centre_date_start"),
    )

class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        Index("idx_bookings_farmer_created", "farmer_id", "created_at"),
        Index("idx_bookings_centre_status", "centre_id", "status"),
        Index("idx_bookings_slot_status", "slot_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    token_number = Column(String(30), unique=True, nullable=False, index=True)
    booking_code = Column(String(16), unique=True, nullable=False, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False, index=True)
    slot_id = Column(Integer, ForeignKey("slots.id"), nullable=False, index=True)
    centre_id = Column(Integer, ForeignKey("centres.id"), nullable=False, index=True)
    crop = Column(String(60), nullable=False)
    quantity_quintals = Column(Float, nullable=False)
    status = Column(SQLEnum(BookingStatus), default=BookingStatus.BOOKED, nullable=False, index=True)
    eta_minutes = Column(Float, default=0.0)
    eta_alert_sent = Column(Boolean, default=False)
    auth_mode = Column(String(30), default="legacy")  # legacy, otp_verified, farmer_jwt
    cancellation_reason = Column(Text, nullable=True)
    cancelled_at = Column(UTCDateTime, nullable=True)
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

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
    timestamp = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))

    booking = relationship("Booking", back_populates="status_events")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(20), nullable=False, index=True)
    phone_masked = Column(String(20), nullable=True)
    channel = Column(String(10), default="SMS")  # SMS, IVR
    direction = Column(String(10), default="OUTBOUND")  # OUTBOUND, INBOUND
    content = Column(Text, nullable=False)
    status = Column(String(20), default="SENT")  # SENT, DELIVERED, RECEIVED
    timestamp = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc), index=True)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.STAFF, nullable=False)
    centre_id = Column(Integer, ForeignKey("centres.id"), nullable=True)
    full_name = Column(String(100), default="")
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (
        Index("idx_audit_entity", "entity_type", "entity_id"),
        Index("idx_audit_timestamp", "timestamp"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(60), default="anonymous", index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(String(50), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), default="127.0.0.1")
    timestamp = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))


class OTPChallenge(Base):
    __tablename__ = "otp_challenges"
    __table_args__ = (
        Index("idx_otp_phone_created", "phone_hash", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    phone_hash = Column(String(64), nullable=False, index=True)
    phone_masked = Column(String(20), nullable=False)
    otp_hash = Column(String(128), nullable=False)
    expires_at = Column(UTCDateTime, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=5, nullable=False)
    consumed_at = Column(UTCDateTime, nullable=True)
    last_sent_at = Column(UTCDateTime, nullable=False)
    request_ip = Column(String(64), nullable=True)
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint("scope", "key", name="uq_idempotency_scope_key"),
        Index("idx_idempotency_expires", "expires_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    scope = Column(String(80), nullable=False)
    key = Column(String(120), nullable=False)
    request_hash = Column(String(128), nullable=False)
    response_status = Column(Integer, nullable=False)
    response_body = Column(Text, nullable=False)
    created_at = Column(UTCDateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(UTCDateTime, nullable=False)
