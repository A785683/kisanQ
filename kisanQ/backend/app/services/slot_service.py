import random
import string
from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.websocket import manager
from backend.app.config import settings
from backend.app.database import engine
from backend.app.models.models import Booking, BookingStatus, Centre, Farmer, Slot, StatusEvent
from backend.app.services.audit_service import log_audit
from backend.app.services.booking_validation_service import validate_booking_request
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.queue_eta_service import recalculate_centre_queue
from backend.app.utils.security import decrypt_phone, encrypt_phone, hash_phone, mask_phone


def generate_booking_code() -> str:
    chars = string.ascii_uppercase + string.digits
    return "BK" + "".join(random.choices(chars, k=5))


def generate_token_number(centre_code: str) -> str:
    parts = (centre_code or "KQ-CEN").split("-")
    short_code = parts[2] if len(parts) >= 3 else (parts[-1][:3] or "CEN")
    rand_num = random.randint(1000, 9999)
    return f"KQ-{short_code}-26-{rand_num}"

async def _get_or_create_farmer(db: AsyncSession, *, cleaned_phone: str, farmer_name: str, state: str, district: str) -> Farmer:
    p_hash = hash_phone(cleaned_phone)
    result = await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))
    farmer = result.scalar_one_or_none()
    if farmer:
        updated = False
        if farmer_name and farmer.name != farmer_name:
            farmer.name = farmer_name
            updated = True
        if state and farmer.state != state:
            farmer.state = state
            updated = True
        if district and farmer.district != district:
            farmer.district = district
            updated = True
        if updated:
            await db.flush()
        return farmer

    farmer = Farmer(
        phone_encrypted=encrypt_phone(cleaned_phone),
        phone_hash=p_hash,
        phone_masked=mask_phone(cleaned_phone),
        name=farmer_name,
        state=state or "Madhya Pradesh",
        district=district or "Indore",
        language_pref="hi",
    )
    db.add(farmer)
    try:
        await db.flush()
        return farmer
    except IntegrityError:
        await db.rollback()
        # Another concurrent request created the same farmer.
        result = await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))
        farmer = result.scalar_one_or_none()
        if not farmer:
            raise
        return farmer


async def book_slot_atomic(
    db: AsyncSession,
    *,
    slot_id: int,
    farmer_name: str,
    phone: str,
    crop: str,
    quantity_quintals: float,
    state: str = "Madhya Pradesh",
    district: str = "Indore",
    user_id: str = "farmer",
    auth_mode: str = "legacy",
    centre_id: int | None = None,
    authenticated_farmer_id: int | None = None,
) -> Booking:
    cleaned_phone = "".join(filter(str.isdigit, phone or ""))[-10:]

    # Lock the slot row to serialize capacity changes and duplicate checks.
    slot_stmt = select(Slot).where(Slot.id == slot_id)
    if engine.dialect.name == "postgresql":
        slot_stmt = slot_stmt.with_for_update()
    slot = (await db.execute(slot_stmt)).scalar_one_or_none()
    if not slot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specified slot does not exist.")
    if centre_id is not None and int(centre_id) != int(slot.centre_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected slot does not belong to the chosen centre.")

    centre = (await db.execute(select(Centre).where(Centre.id == slot.centre_id))).scalar_one_or_none()
    if not centre:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Procurement centre not found.")

    validate_booking_request(centre=centre, slot=slot, crop=crop, quantity_quintals=quantity_quintals)

    if authenticated_farmer_id is not None:
        farmer = await db.get(Farmer, int(authenticated_farmer_id))
        if not farmer:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authenticated farmer account not found.")
        if farmer_name and farmer.name != farmer_name:
            farmer.name = farmer_name
        try:
            cleaned_phone = "".join(filter(str.isdigit, decrypt_phone(farmer.phone_encrypted)))[-10:]
        except Exception:
            cleaned_phone = ""
        if len(cleaned_phone) != 10:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Authenticated farmer phone record is invalid; please re-verify your account.")
        await db.flush()
    else:
        if len(cleaned_phone) != 10:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid 10-digit Indian mobile number.")
        farmer = await _get_or_create_farmer(db, cleaned_phone=cleaned_phone, farmer_name=farmer_name, state=state, district=district)

    if settings.ENFORCE_DAILY_BOOKING_LIMIT:
        duplicate_stmt = (
            select(Booking.id)
            .join(Slot, Booking.slot_id == Slot.id)
            .where(
                and_(
                    Booking.farmer_id == farmer.id,
                    Slot.date == slot.date,
                    Booking.status != BookingStatus.CANCELLED,
                )
            )
            .limit(1)
        )
        existing = (await db.execute(duplicate_stmt)).scalar_one_or_none()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an active booking for this date. Please cancel it before booking another slot.",
            )

    # Atomic capacity increment. Re-check after lock/read for SQLite concurrency safety.
    inc = await db.execute(
        update(Slot)
        .where(and_(Slot.id == slot_id, Slot.booked_count < Slot.total_capacity))
        .values(booked_count=Slot.booked_count + 1, version=Slot.version + 1)
    )
    if inc.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slot is completely full. Please choose another time slot.")

    # Refresh slot after increment
    slot = (await db.execute(select(Slot).where(Slot.id == slot_id))).scalar_one()

    # Create booking with collision retries for generated identifiers.
    # Use savepoint so token/code collision does not roll back the capacity increment.
    booking = None
    for _ in range(8):
        token_number = generate_token_number(centre.code)
        booking_code = generate_booking_code()
        candidate = Booking(
            token_number=token_number,
            booking_code=booking_code,
            farmer_id=farmer.id,
            slot_id=slot.id,
            centre_id=centre.id,
            crop=crop,
            quantity_quintals=float(quantity_quintals),
            status=BookingStatus.BOOKED,
            eta_minutes=15.0,
            eta_alert_sent=False,
            auth_mode=auth_mode,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        try:
            async with db.begin_nested():
                db.add(candidate)
                await db.flush()
            booking = candidate
            break
        except IntegrityError:
            # token/booking_code collision or other constraint; retry with new identifiers.
            booking = None
            continue
    if booking is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not generate a unique booking token. Please retry.")

    event = StatusEvent(
        booking_id=booking.id,
        from_status=None,
        to_status=BookingStatus.BOOKED.value,
        note=f"Slot booked for {crop} ({quantity_quintals} Qtl) on {slot.date} {slot.start_time.strftime('%H:%M')}",
        is_manual=False,
        updated_by=user_id,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(event)

    await db.commit()
    await db.refresh(booking)

    await log_audit(
        db=db,
        action="BOOK_SLOT_SUCCESS",
        entity_type="BOOKING",
        entity_id=str(booking.id),
        details={
            "token": booking.token_number,
            "slot_id": slot_id,
            "crop": crop,
            "quantity": quantity_quintals,
            "auth_mode": auth_mode,
        },
        user_id=user_id,
    )

    # Best-effort notification after commit.
    try:
        comms = get_comms_provider()
        sms_text = (
            f"किसानQ: आपका स्लॉट बुक हो गया है!\n"
            f"टोकन नं: {booking.token_number}\n"
            f"केंद्र: {centre.name_hi} ({centre.code})\n"
            f"दिनांक: {slot.date.strftime('%d-%m-%Y')} समय: {slot.start_time.strftime('%I:%M %p')}\n"
            f"फसल: {crop} ({quantity_quintals} क्विंटल)\n"
            f"स्थिति जांचें: STATUS {booking.token_number} लिखकर 56161 पर भेजें।"
        )
        await comms.send_sms(db, cleaned_phone, sms_text)
    except Exception:
        # Never fail a committed booking due to notification issues.
        pass

    try:
        await recalculate_centre_queue(db, centre.id)
    except Exception:
        pass
    try:
        await manager.broadcast(
            f"centre_{centre.id}",
            {
                "type": "QUEUE_UPDATED",
                "centre_id": centre.id,
                "booking_id": booking.id,
                "token_number": booking.token_number,
            },
        )
    except Exception:
        pass

    return booking
