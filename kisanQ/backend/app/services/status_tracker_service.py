from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.models import Booking, StatusEvent, BookingStatus, Farmer, Centre, Slot
from backend.app.services.audit_service import log_audit
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.queue_eta_service import recalculate_centre_queue, update_centre_ewma
from backend.app.utils.security import decrypt_phone
from backend.app.api.websocket import manager

STAGE_SMS_TEMPLATES = {
    BookingStatus.ARRIVED.value: "किसानQ: टोकन {token} की केंद्र पर उपस्थिति दर्ज हो गई है। कृपया तौल कांटे (Weighbridge) की ओर बढ़ें।",
    BookingStatus.WEIGHED.value: "किसानQ: टोकन {token} का वजन दर्ज कर लिया गया है। फसल अब गुणवत्ता परीक्षण (Quality Inspection) के लिए भेजी गई है।",
    BookingStatus.QUALITY_CHECK.value: "किसानQ: टोकन {token} का गुणवत्ता परीक्षण सफलतापूर्वक संपन्न हुआ। उपार्जन स्वीकृति पत्र तैयार किया जा रहा है।",
    BookingStatus.PROCURED.value: "किसानQ: टोकन {token} की फसल उपार्जित कर ली गई है। रसीद जारी कर दी गई है। भुगतान प्रक्रिया प्रारंभ हो चुकी है।",
    BookingStatus.PAYMENT.value: "किसानQ: टोकन {token} के उपार्जन का भुगतान बैंक खाते (DBT) में अंतरित कर दिया गया है। किसानQ का उपयोग करने के लिए धन्यवाद!",
    BookingStatus.CANCELLED.value: "किसानQ: आपका टोकन {token} अनुरोधानुसार निरस्त कर दिया गया है।"
}

async def update_booking_status(
    db: AsyncSession,
    booking_id: int,
    to_status: str,
    note: Optional[str] = None,
    is_manual: bool = False,
    manual_reason: Optional[str] = None,
    updated_by: str = "staff",
    ip_address: str = "127.0.0.1"
) -> Booking:
    # 1. Fetch booking with relations
    stmt = (
        select(Booking, Farmer, Centre)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .where(Booking.id == booking_id)
    )
    result = await db.execute(stmt)
    row = result.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    booking, farmer, centre = row
    from_status = booking.status.value

    # Validate target status
    try:
        new_status_enum = BookingStatus(to_status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid target status: {to_status}")

    # 2. If transitioning to PROCURED, calculate duration from arrival to update EWMA
    if new_status_enum == BookingStatus.PROCURED:
        # find ARRIVED event
        arrived_stmt = select(StatusEvent).where(
            StatusEvent.booking_id == booking.id,
            StatusEvent.to_status == BookingStatus.ARRIVED.value
        ).order_by(StatusEvent.timestamp.asc())
        arrived_res = await db.execute(arrived_stmt)
        arrived_ev = arrived_res.scalar_one_or_none()
        if arrived_ev and arrived_ev.timestamp:
            arrived_ts = arrived_ev.timestamp
            if arrived_ts.tzinfo is None:
                arrived_ts = arrived_ts.replace(tzinfo=timezone.utc)
            elapsed_minutes = max(5.0, (datetime.now(timezone.utc) - arrived_ts).total_seconds() / 60.0)
            await update_centre_ewma(booking.centre_id, elapsed_minutes)

    # 3. Update Booking
    booking.status = new_status_enum
    booking.updated_at = datetime.now(timezone.utc)

    # 4. Record StatusEvent
    event = StatusEvent(
        booking_id=booking.id,
        from_status=from_status,
        to_status=to_status,
        note=note or f"Status transitioned to {to_status}",
        is_manual=is_manual,
        manual_reason=manual_reason if is_manual else None,
        updated_by=updated_by,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(event)
    await db.commit()
    await db.refresh(booking)

    # 5. Audit Log
    await log_audit(
        db=db,
        action=f"STATUS_CHANGE_{to_status}",
        entity_type="BOOKING",
        entity_id=str(booking.id),
        details={
            "from_status": from_status,
            "to_status": to_status,
            "is_manual": is_manual,
            "manual_reason": manual_reason,
            "updated_by": updated_by
        },
        user_id=updated_by,
        ip_address=ip_address
    )

    # 6. Recalculate live queue and wait-time ETA for centre
    await recalculate_centre_queue(db, booking.centre_id)
    await manager.broadcast(
        f"centre_{booking.centre_id}",
        {
            "type": "QUEUE_UPDATED",
            "centre_id": booking.centre_id,
            "booking_id": booking.id,
            "status": new_status_enum.value,
        },
    )

    # 7. Send notification SMS
    comms = get_comms_provider()
    template = STAGE_SMS_TEMPLATES.get(to_status)
    if template:
        sms_body = template.format(token=booking.token_number)
        phone_plain = decrypt_phone(farmer.phone_encrypted)
        await comms.send_sms(db, phone_plain, sms_body)

    return booking


async def cancel_booking_atomic(
    db: AsyncSession,
    booking_id: int,
    reason: Optional[str] = "Cancelled by farmer",
    updated_by: str = "farmer",
    ip_address: str = "127.0.0.1",
) -> Booking:
    """
    Atomically cancels a booking and releases its slot capacity exactly once.
    Prevents duplicate cancellations from decrementing slot.booked_count twice.
    """
    booking = await db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    if booking.status == BookingStatus.CANCELLED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Booking is already cancelled.")

    # Release slot capacity in the same transaction before update_booking_status commits
    await db.execute(
        update(Slot)
        .where(and_(Slot.id == booking.slot_id, Slot.booked_count > 0))
        .values(booked_count=Slot.booked_count - 1)
    )

    return await update_booking_status(
        db=db,
        booking_id=booking_id,
        to_status=BookingStatus.CANCELLED.value,
        note=reason,
        is_manual=True,
        manual_reason=reason,
        updated_by=updated_by,
        ip_address=ip_address,
    )
