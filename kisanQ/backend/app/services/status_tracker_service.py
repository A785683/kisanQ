from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.websocket import manager
from backend.app.models.models import Booking, BookingStatus, Centre, Farmer, Slot, StatusEvent
from backend.app.services.audit_service import log_audit
from backend.app.services.booking_state_machine import CAPACITY_CONSUMING_STATUSES, can_transition
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.queue_eta_service import recalculate_centre_queue, update_centre_ewma
from backend.app.utils.security import decrypt_phone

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
    ip_address: str = "127.0.0.1",
    user_role: str = "staff",
) -> Booking:
    stmt = (
        select(Booking, Farmer, Centre)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .where(Booking.id == booking_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    booking, farmer, _centre = row
    from_status = booking.status.value

    try:
        new_status_enum = BookingStatus(to_status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid target status: {to_status}")

    if new_status_enum == BookingStatus.CANCELLED:
        return await cancel_booking_atomic(
            db=db,
            booking_id=booking_id,
            reason=manual_reason or note or "Cancelled",
            updated_by=updated_by,
            ip_address=ip_address,
            user_role=user_role,
        )

    transition = can_transition(from_status, new_status_enum.value, is_manual=is_manual, role=user_role)
    if not transition.allowed and user_role in {"staff", "admin"}:
        # Allow forward operational jumps for staff/admin to preserve existing dashboard behavior.
        order = [BookingStatus.BOOKED.value, BookingStatus.ARRIVED.value, BookingStatus.WEIGHED.value, BookingStatus.QUALITY_CHECK.value, BookingStatus.PROCURED.value, BookingStatus.PAYMENT.value]
        if from_status in order and new_status_enum.value in order and order.index(new_status_enum.value) > order.index(from_status):
            transition = type("T", (), {"allowed": True, "reason": ""})()
    if not transition.allowed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=transition.reason)

    if is_manual and not (manual_reason or note):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Manual status updates require a reason.")

    if new_status_enum == BookingStatus.PROCURED:
        arrived_stmt = (
            select(StatusEvent)
            .where(StatusEvent.booking_id == booking.id, StatusEvent.to_status == BookingStatus.ARRIVED.value)
            .order_by(StatusEvent.timestamp.asc())
        )
        arrived_ev = (await db.execute(arrived_stmt)).scalar_one_or_none()
        if arrived_ev and arrived_ev.timestamp:
            arrived_ts = arrived_ev.timestamp
            if arrived_ts.tzinfo is None:
                arrived_ts = arrived_ts.replace(tzinfo=timezone.utc)
            elapsed_minutes = max(5.0, (datetime.now(timezone.utc) - arrived_ts).total_seconds() / 60.0)
            await update_centre_ewma(booking.centre_id, elapsed_minutes)

    booking.status = new_status_enum
    booking.updated_at = datetime.now(timezone.utc)
    if new_status_enum in {BookingStatus.PROCURED, BookingStatus.PAYMENT}:
        booking.cancellation_reason = None
        booking.cancelled_at = None

    db.add(
        StatusEvent(
            booking_id=booking.id,
            from_status=from_status,
            to_status=new_status_enum.value,
            note=note or f"Status transitioned to {new_status_enum.value}",
            is_manual=is_manual,
            manual_reason=manual_reason if is_manual else None,
            updated_by=updated_by,
            timestamp=datetime.now(timezone.utc),
        )
    )

    await db.commit()
    await db.refresh(booking)

    await log_audit(
        db=db,
        action=f"STATUS_CHANGE_{new_status_enum.value}",
        entity_type="BOOKING",
        entity_id=str(booking.id),
        details={
            "from_status": from_status,
            "to_status": new_status_enum.value,
            "is_manual": is_manual,
            "manual_reason": manual_reason,
            "updated_by": updated_by,
        },
        user_id=updated_by,
        ip_address=ip_address,
    )

    try:
        await recalculate_centre_queue(db, booking.centre_id)
    except Exception:
        pass
    try:
        await manager.broadcast(
            f"centre_{booking.centre_id}",
            {
                "type": "QUEUE_UPDATED",
                "centre_id": booking.centre_id,
                "booking_id": booking.id,
                "status": new_status_enum.value,
            },
        )
    except Exception:
        pass

    template = STAGE_SMS_TEMPLATES.get(new_status_enum.value)
    if template:
        try:
            comms = get_comms_provider()
            sms_body = template.format(token=booking.token_number)
            phone_plain = decrypt_phone(farmer.phone_encrypted)
            await comms.send_sms(db, phone_plain, sms_body)
        except Exception:
            pass

    return booking


async def cancel_booking_atomic(
    db: AsyncSession,
    booking_id: int,
    reason: Optional[str] = "Cancelled by farmer",
    updated_by: str = "farmer",
    ip_address: str = "127.0.0.1",
    user_role: str = "farmer",
) -> Booking:
    """Cancel a booking and release capacity exactly once inside one transaction."""
    stmt = (
        select(Booking, Farmer)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(Booking.id == booking_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    booking, farmer = row

    from_status = booking.status.value
    if from_status == BookingStatus.CANCELLED.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking is already cancelled.")
    if from_status in {BookingStatus.PROCURED.value, BookingStatus.PAYMENT.value}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Completed bookings cannot be cancelled.")

    transition = can_transition(from_status, BookingStatus.CANCELLED.value, is_manual=True, role=user_role)
    if not transition.allowed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=transition.reason)

    now = datetime.now(timezone.utc)
    capacity_released = False
    if from_status in CAPACITY_CONSUMING_STATUSES:
        res = await db.execute(
            update(Slot)
            .where(and_(Slot.id == booking.slot_id, Slot.booked_count > 0))
            .values(booked_count=Slot.booked_count - 1, version=Slot.version + 1)
        )
        capacity_released = res.rowcount > 0

    booking.status = BookingStatus.CANCELLED
    booking.cancellation_reason = reason
    booking.cancelled_at = now
    booking.updated_at = now

    db.add(
        StatusEvent(
            booking_id=booking.id,
            from_status=from_status,
            to_status=BookingStatus.CANCELLED.value,
            note=reason or "Booking cancelled",
            is_manual=True,
            manual_reason=reason,
            updated_by=updated_by,
            timestamp=now,
        )
    )

    await db.commit()
    await db.refresh(booking)

    await log_audit(
        db=db,
        action="STATUS_CHANGE_CANCELLED",
        entity_type="BOOKING",
        entity_id=str(booking.id),
        details={
            "from_status": from_status,
            "to_status": BookingStatus.CANCELLED.value,
            "capacity_released": capacity_released,
            "manual_reason": reason,
            "updated_by": updated_by,
        },
        user_id=updated_by,
        ip_address=ip_address,
    )

    try:
        await recalculate_centre_queue(db, booking.centre_id)
    except Exception:
        pass
    try:
        await manager.broadcast(
            f"centre_{booking.centre_id}",
            {
                "type": "QUEUE_UPDATED",
                "centre_id": booking.centre_id,
                "booking_id": booking.id,
                "status": BookingStatus.CANCELLED.value,
            },
        )
    except Exception:
        pass

    try:
        comms = get_comms_provider()
        sms_body = STAGE_SMS_TEMPLATES[BookingStatus.CANCELLED.value].format(token=booking.token_number)
        phone_plain = decrypt_phone(farmer.phone_encrypted)
        await comms.send_sms(db, phone_plain, sms_body)
    except Exception:
        pass

    return booking
