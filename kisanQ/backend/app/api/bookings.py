from typing import Optional

import hashlib
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.auth import get_current_user, require_role
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.models import Booking, Centre, Farmer, IdempotencyKey, Slot, StatusEvent
from backend.app.schemas.schemas import BookingCreate, BookingResponse
from backend.app.services.slot_service import book_slot_atomic
from backend.app.services.status_tracker_service import cancel_booking_atomic
from backend.app.utils.security import hash_phone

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
    user: Optional[dict] = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    role = user.get("role") if user else None
    user_id = user.get("sub", "farmer_public") if user else "farmer_public"
    auth_mode = "legacy"

    # Simple idempotency for booking create (protects retries/double-click/offline replay).
    idem_scope = f"booking_create:{user_id}"
    req_hash = hashlib.sha256(payload.model_dump_json().encode("utf-8")).hexdigest()
    if idempotency_key:
        now = datetime.now(timezone.utc)
        existing = (await db.execute(select(IdempotencyKey).where(IdempotencyKey.scope == idem_scope, IdempotencyKey.key == idempotency_key))).scalar_one_or_none()
        if existing and existing.expires_at > now:
            if existing.request_hash != req_hash:
                raise HTTPException(status_code=409, detail="Idempotency-Key reuse with different booking payload.")
            return json.loads(existing.response_body)
        if existing and existing.expires_at <= now:
            await db.delete(existing)
            await db.commit()

    # If authenticated farmer, bind booking to that farmer identity.
    authenticated_farmer_id = None
    if role == "farmer":
        farmer_id = user.get("farmer_id")
        if not farmer_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid farmer session.")
        db_farmer = await db.get(Farmer, int(farmer_id))
        if not db_farmer:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Farmer account not found.")
        authenticated_farmer_id = db_farmer.id
        if not payload.farmer_name.strip():
            payload.farmer_name = db_farmer.name
        # If phone provided, it must match; if omitted/placeholder, use authenticated farmer.
        req_phone = "".join(filter(str.isdigit, payload.phone or ""))[-10:]
        if req_phone and hash_phone(req_phone) != db_farmer.phone_hash:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Authenticated farmer phone does not match booking phone.")
        auth_mode = "farmer_jwt"

    booking = await book_slot_atomic(
        db=db,
        slot_id=payload.slot_id,
        farmer_name=payload.farmer_name,
        phone=payload.phone,
        crop=payload.crop,
        quantity_quintals=payload.quantity_quintals,
        state=payload.state or "Madhya Pradesh",
        district=payload.district or "Indore",
        user_id=user_id,
        auth_mode=auth_mode,
        centre_id=payload.centre_id,
        authenticated_farmer_id=authenticated_farmer_id,
    )

    slot = await db.get(Slot, booking.slot_id)
    centre = await db.get(Centre, booking.centre_id)
    farmer = await db.get(Farmer, booking.farmer_id)
    resp = _format_booking_response(booking, slot, centre, farmer)
    if idempotency_key:
        rec = IdempotencyKey(
            scope=idem_scope,
            key=idempotency_key,
            request_hash=req_hash,
            response_status=200,
            response_body=json.dumps(resp, default=str),
            created_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
        db.add(rec)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
    return resp

@router.get("/track/{token_or_code}")
async def track_booking(
    token_or_code: str,
    phone_last4: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user: Optional[dict] = Depends(get_current_user),
):
    cleaned_query = token_or_code.strip().upper()
    stmt = (
        select(Booking, Slot, Centre, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where((Booking.token_number == cleaned_query) | (Booking.booking_code == cleaned_query))
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No booking found with this Token Number or Booking Code.")
    b, s, c, f = row

    role = user.get("role") if user else None
    authorized = False
    if role == "admin":
        authorized = True
    elif role == "staff":
        authorized = user.get("centre_id") is None or int(user.get("centre_id")) == int(b.centre_id)
    elif role == "farmer":
        authorized = int(user.get("farmer_id") or -1) == int(b.farmer_id)

    if not authorized:
        last4 = "".join(ch for ch in (phone_last4 or "") if ch.isdigit())[-4:]
        farmer_last4 = "".join(ch for ch in (f.phone_masked or "") if ch.isdigit())[-4:]
        if settings.ALLOW_LEGACY_TOKEN_TRACK and last4 and farmer_last4 and last4 == farmer_last4:
            authorized = True
        else:
            # Avoid leaking booking existence details beyond generic unauthorized.
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or matching phone_last4 is required to track this booking.",
            )

    ev_res = await db.execute(select(StatusEvent).where(StatusEvent.booking_id == b.id).order_by(StatusEvent.timestamp.asc()))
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
                "timestamp": ev.timestamp,
            }
            for ev in events
        ],
    }

@router.get("/by-phone")
async def list_farmer_bookings(
    phone: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer", "staff", "admin"])),
):
    role = user.get("role")
    if role == "farmer":
        user_phone = "".join(filter(str.isdigit, user.get("phone", "")))[-10:]
        requested_phone = "".join(filter(str.isdigit, phone))[-10:] if phone else user_phone
        if not requested_phone or requested_phone != user_phone:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Farmers can only view their own bookings.")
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
        stmt = stmt.where(Booking.centre_id == int(user.get("centre_id")))

    rows = (await db.execute(stmt)).all()
    return [_format_booking_response(b, s, c, f) for (b, s, c, f) in rows]


@router.get("/my")
async def my_bookings(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer"])),
):
    farmer_id = user.get("farmer_id")
    if not farmer_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid farmer session.")
    stmt = (
        select(Booking, Slot, Centre, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Centre, Booking.centre_id == Centre.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(Booking.farmer_id == int(farmer_id))
        .order_by(Booking.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [_format_booking_response(b, s, c, f) for (b, s, c, f) in rows]

@router.post("/{booking_id}/cancel")
async def cancel_booking(
    booking_id: int,
    reason: Optional[str] = "Cancelled by farmer",
    token_or_code: Optional[str] = Query(default=None),
    phone_last4: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user: Optional[dict] = Depends(get_current_user),
):
    row = (
        await db.execute(
            select(Booking, Farmer)
            .join(Farmer, Booking.farmer_id == Farmer.id)
            .where(Booking.id == booking_id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    existing, farmer = row

    role = user.get("role") if user else None
    updated_by = "farmer"
    user_role = "farmer"
    authorized = False

    if role == "admin":
        authorized = True
        updated_by = user.get("username", "admin")
        user_role = "admin"
    elif role == "staff":
        if user.get("centre_id") is not None and int(user.get("centre_id")) != int(existing.centre_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff user is not authorized for this centre.")
        authorized = True
        updated_by = user.get("username", "staff")
        user_role = "staff"
    elif role == "farmer":
        if int(user.get("farmer_id") or -1) != int(existing.farmer_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to cancel another farmer's booking.")
        authorized = True
        updated_by = user.get("sub", "farmer")
        user_role = "farmer"
    else:
        cleaned = (token_or_code or "").strip().upper()
        last4 = "".join(ch for ch in (phone_last4 or "") if ch.isdigit())[-4:]
        farmer_last4 = "".join(ch for ch in (farmer.phone_masked or "") if ch.isdigit())[-4:]
        token_match = cleaned in {existing.token_number, existing.booking_code}
        # Backward-compatible legacy path: token_or_code match is accepted when explicitly enabled.
        # If phone_last4 is provided, validate it for stronger verification.
        if settings.ALLOW_LEGACY_TOKEN_CANCEL and token_match and (not last4 or last4 == farmer_last4):
            authorized = True
            updated_by = "farmer_token"
            user_role = "farmer"

    if not authorized:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is required to cancel this booking.")

    await cancel_booking_atomic(
        db=db,
        booking_id=booking_id,
        reason=reason or "Cancelled",
        updated_by=updated_by,
        ip_address="127.0.0.1",
        user_role=user_role,
    )
    return {"success": True, "message": "Booking successfully cancelled."}
