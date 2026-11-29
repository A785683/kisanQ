from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.models.models import Booking, Slot, Centre, Farmer, StatusEvent, BookingStatus
from backend.app.schemas.schemas import BookingCreate, BookingResponse, StatusEventResponse
from backend.app.services.slot_service import book_slot_atomic
from backend.app.services.status_tracker_service import cancel_booking_atomic
from backend.app.utils.security import hash_phone, mask_phone
from backend.app.api.auth import get_current_user, require_role

router = APIRouter(prefix="/bookings", tags=["Bookings"])

def _format_booking_response(b: Booking, s: Slot, c: Centre, f: Farmer) -> BookingResponse:
    return BookingResponse(
        id=b.id,
        token_number=b.token_number,
        booking_code=b.booking_code,
        crop=b.crop,
        quantity_quintals=b.quantity_quintals,
        status=b.status.value,
        eta_minutes=b.eta_minutes or 0.0,
        centre_name_en=c.name_en,
        centre_name_hi=c.name_hi,
        centre_code=c.code,
        slot_date=s.date.strftime("%d-%m-%Y"),
        slot_time=f"{s.start_time.strftime('%I:%M %p')} - {s.end_time.strftime('%I:%M %p')}",
        farmer_name=f.name,
        phone_masked=f.phone_masked,
        created_at=b.created_at,
        updated_at=b.updated_at
    )

@router.post("", response_model=BookingResponse)
async def create_booking(
    payload: BookingCreate,
    db: AsyncSession = Depends(get_db),
    user: Optional[dict] = Depends(get_current_user)
):
    user_id = user.get("sub", "farmer_public") if user else "farmer_public"
    booking = await book_slot_atomic(
        db=db,
        slot_id=payload.slot_id,
        farmer_name=payload.farmer_name,
        phone=payload.phone,
        crop=payload.crop,
        quantity_quintals=payload.quantity_quintals,
        state=payload.state or "Madhya Pradesh",
        district=payload.district or "Indore",
        user_id=user_id
    )

    # Fetch relations
    slot = await db.get(Slot, booking.slot_id)
    centre = await db.get(Centre, booking.centre_id)
    farmer = await db.get(Farmer, booking.farmer_id)

    return _format_booking_response(booking, slot, centre, farmer)

@router.get("/track/{token_or_code}")
async def track_booking(token_or_code: str, db: AsyncSession = Depends(get_db)):
    cleaned_query = token_or_code.strip().upper()
    stmt = (
        select(Booking, Slot, Centre, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(
            (Booking.token_number == cleaned_query) | 
            (Booking.booking_code == cleaned_query)
        )
    )
    result = await db.execute(stmt)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No booking found with this Token Number or Booking Code."
        )
    b, s, c, f = row

    # Fetch timeline / events
    ev_stmt = select(StatusEvent).where(StatusEvent.booking_id == b.id).order_by(StatusEvent.timestamp.asc())
    ev_res = await db.execute(ev_stmt)
    events = ev_res.scalars().all()

    resp = _format_booking_response(b, s, c, f)
    return {
        "booking": resp,
        "timeline": [
            {
                "id": ev.id,
                "from_status": ev.from_status,
                "to_status": ev.to_status,
                "note": ev.note,
                "is_manual": ev.is_manual,
                "manual_reason": ev.manual_reason,
                "updated_by": ev.updated_by,
                "timestamp": ev.timestamp
            } for ev in events
        ]
    }

@router.get("/by-phone")
async def list_farmer_bookings(
    phone: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer", "staff", "admin"]))
):
    role = user.get("role")
    if role == "farmer":
        user_phone = "".join(filter(str.isdigit, user.get("phone", "")))[-10:]
        requested_phone = "".join(filter(str.isdigit, phone))[-10:] if phone else user_phone
        if not requested_phone or requested_phone != user_phone:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farmers can only view their own bookings."
            )
        cleaned_phone = user_phone
    else:
        if not phone:
            raise HTTPException(status_code=400, detail="Phone parameter is required.")
        cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]

    p_hash = hash_phone(cleaned_phone)

    stmt = (
        select(Booking, Slot, Centre, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(Farmer.phone_hash == p_hash)
        .order_by(Booking.created_at.desc())
    )
    if role == "staff" and user.get("centre_id") is not None:
        stmt = stmt.where(Booking.centre_id == user.get("centre_id"))

    result = await db.execute(stmt)
    rows = result.all()

    return [_format_booking_response(b, s, c, f) for (b, s, c, f) in rows]

@router.post("/{booking_id}/cancel")
async def cancel_booking(
    booking_id: int, 
    reason: Optional[str] = "Cancelled by farmer",
    token_or_code: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user: Optional[dict] = Depends(get_current_user)
):
    existing = await db.get(Booking, booking_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    role = user.get("role") if user else None
    updated_by = "farmer"
    if role == "admin":
        updated_by = user.get("username", "admin")
    elif role == "staff":
        if user.get("centre_id") is not None and user.get("centre_id") != existing.centre_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff user is not authorized for this centre.")
        updated_by = user.get("username", "staff")
    elif role == "farmer":
        if existing.farmer_id != user.get("farmer_id"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to cancel another farmer's booking.")
        updated_by = user.get("sub", "farmer")
    else:
        cleaned = (token_or_code or "").strip().upper()
        if not cleaned or cleaned not in (existing.token_number, existing.booking_code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or matching token_or_code is required to cancel this booking."
            )

    await cancel_booking_atomic(
        db=db,
        booking_id=booking_id,
        reason=reason,
        updated_by=updated_by
    )

    return {"success": True, "message": "Booking successfully cancelled."}
