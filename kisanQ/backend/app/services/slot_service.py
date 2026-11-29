import uuid
import random
import string
from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.models import Slot, Booking, Farmer, Centre, StatusEvent, BookingStatus
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.audit_service import log_audit
from backend.app.services.queue_eta_service import recalculate_centre_queue
from backend.app.api.websocket import manager
from backend.app.utils.security import encrypt_phone, hash_phone, mask_phone
from backend.app.database import engine

def generate_booking_code() -> str:
    # 6-character alphanumeric code for quick SMS/IVR entry
    chars = string.ascii_uppercase + string.digits
    return "BK" + "".join(random.choices(chars, k=5))

def generate_token_number(centre_code: str) -> str:
    # Format: KQ-IND-26-XXXX
    parts = centre_code.split("-")
    short_code = parts[2] if len(parts) >= 3 else "CEN"
    rand_num = random.randint(1000, 9999)
    return f"KQ-{short_code}-26-{rand_num}"

async def book_slot_atomic(
    db: AsyncSession,
    slot_id: int,
    farmer_name: str,
    phone: str,
    crop: str,
    quantity_quintals: float,
    state: str = "Madhya Pradesh",
    district: str = "Indore",
    user_id: str = "farmer"
) -> Booking:
    """
    Executes slot booking inside ONE atomic transaction with row locking.
    Guarantees zero double-booking under concurrent load.
    """
    cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
    p_hash = hash_phone(cleaned_phone)
    p_enc = encrypt_phone(cleaned_phone)
    p_masked = mask_phone(cleaned_phone)

    # 1. Acquire Row Lock on Slot (SELECT ... FOR UPDATE) for Postgres
    if engine.dialect.name == "postgresql":
        lock_stmt = select(Slot).where(Slot.id == slot_id).with_for_update()
        lock_res = await db.execute(lock_stmt)
        locked_slot = lock_res.scalar_one_or_none()
        if not locked_slot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specified slot does not exist.")
        if locked_slot.booked_count >= locked_slot.total_capacity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Slot is completely full. Please choose another time slot."
            )

    # Atomic decrement of remaining capacity / increment of booked_count
    from sqlalchemy import update, and_
    update_stmt = (
        update(Slot)
        .where(and_(Slot.id == slot_id, Slot.booked_count < Slot.total_capacity))
        .values(booked_count=Slot.booked_count + 1, version=Slot.version + 1)
    )
    update_result = await db.execute(update_stmt)
    if update_result.rowcount == 0:
        # Check if slot exists or was just full
        check_slot = (await db.execute(select(Slot).where(Slot.id == slot_id))).scalar_one_or_none()
        if not check_slot:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specified slot does not exist.")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot is completely full. Please choose another time slot."
        )

    # Fetch updated slot
    slot_res = await db.execute(select(Slot).where(Slot.id == slot_id))
    slot = slot_res.scalar_one()

    # 2. Get Centre Details
    centre_result = await db.execute(select(Centre).where(Centre.id == slot.centre_id))
    centre = centre_result.scalar_one_or_none()
    if not centre:
        raise HTTPException(status_code=404, detail="Procurement centre not found.")

    # 3. Find or Create Farmer
    farmer_result = await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))
    farmer = farmer_result.scalar_one_or_none()
    if not farmer:
        farmer = Farmer(
            phone_encrypted=p_enc,
            phone_hash=p_hash,
            phone_masked=p_masked,
            name=farmer_name,
            state=state,
            district=district,
            language_pref="hi"
        )
        db.add(farmer)
        await db.flush()
    else:
        if farmer_name and farmer.name != farmer_name:
            farmer.name = farmer_name

    # 4. Create booking record
    token_number = generate_token_number(centre.code)
    booking_code = generate_booking_code()

    booking = Booking(
        token_number=token_number,
        booking_code=booking_code,
        farmer_id=farmer.id,
        slot_id=slot.id,
        centre_id=centre.id,
        crop=crop,
        quantity_quintals=quantity_quintals,
        status=BookingStatus.BOOKED,
        eta_minutes=15.0,  # initial placeholder ETA
        eta_alert_sent=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    db.add(booking)
    await db.flush()

    # 5. Record initial Status Event
    initial_event = StatusEvent(
        booking_id=booking.id,
        from_status=None,
        to_status=BookingStatus.BOOKED.value,
        note=f"Slot booked for {crop} ({quantity_quintals} Qtl) on {slot.date} {slot.start_time.strftime('%H:%M')}",
        is_manual=False,
        updated_by=user_id,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(initial_event)

    # 6. Commit the transaction atomically
    await db.commit()
    await db.refresh(booking)

    # 7. Audit log & Confirmation SMS
    await log_audit(
        db=db,
        action="BOOK_SLOT_SUCCESS",
        entity_type="BOOKING",
        entity_id=str(booking.id),
        details={"token": token_number, "slot_id": slot_id, "crop": crop, "quantity": quantity_quintals},
        user_id=user_id
    )

    comms = get_comms_provider()
    sms_text = (
        f"किसानQ: आपका स्लॉट बुक हो गया है!\n"
        f"टोकन नं: {token_number}\n"
        f"केंद्र: {centre.name_hi} ({centre.code})\n"
        f"दिनांक: {slot.date.strftime('%d-%m-%Y')} समय: {slot.start_time.strftime('%I:%M %p')}\n"
        f"फसल: {crop} ({quantity_quintals} क्विंटल)\n"
        f"स्थिति जांचें: STATUS {token_number} लिखकर 56161 पर भेजें।"
    )
    await comms.send_sms(db, cleaned_phone, sms_text)

    # 8. Refresh queue cache/ETAs and notify connected staff dashboards after commit
    await recalculate_centre_queue(db, centre.id)
    await manager.broadcast(
        f"centre_{centre.id}",
        {
            "type": "QUEUE_UPDATED",
            "centre_id": centre.id,
            "booking_id": booking.id,
            "token_number": token_number,
        },
    )

    return booking
