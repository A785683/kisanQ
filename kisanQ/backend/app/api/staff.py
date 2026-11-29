from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, date
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.models.models import Booking, Slot, Centre, Farmer, StatusEvent, BookingStatus, AuditLog
from backend.app.schemas.schemas import StatusTransitionRequest
from backend.app.services.status_tracker_service import update_booking_status
from backend.app.services.queue_eta_service import recalculate_centre_queue, get_centre_ewma
from backend.app.api.auth import require_role

router = APIRouter(prefix="/staff", tags=["Staff Management"])

def _ensure_centre_access(user: dict, centre_id: int) -> None:
    if user.get("role") == "staff" and user.get("centre_id") is not None and user.get("centre_id") != centre_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff user is not authorized to access this centre."
        )

class OfflineSyncItem(BaseModel):
    booking_id: int
    to_status: str
    note: Optional[str] = None
    manual_reason: Optional[str] = None
    client_timestamp: str

class OfflineSyncBatch(BaseModel):
    centre_id: int
    updates: List[OfflineSyncItem]

@router.get("/board/{centre_id}")
async def get_staff_board(
    centre_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["staff", "admin"]))
):
    _ensure_centre_access(user, centre_id)
    centre = await db.get(Centre, centre_id)
    if not centre:
        raise HTTPException(status_code=404, detail="Centre not found.")

    # Live queue with recalculation
    queue_items = await recalculate_centre_queue(db, centre_id)
    ewma_minutes = await get_centre_ewma(centre_id)

    # Next token waiting to be called
    next_waiting = None
    for item in queue_items:
        if item["status"] == BookingStatus.BOOKED.value:
            next_waiting = item
            break

    # Stats for today
    today = date.today()
    slots_res = await db.execute(
        select(Slot).where(and_(Slot.centre_id == centre_id, Slot.date == today))
    )
    today_slots = slots_res.scalars().all()
    total_capacity = sum(s.total_capacity for s in today_slots)
    total_booked = sum(s.booked_count for s in today_slots)

    # Procured count
    procured_res = await db.execute(
        select(Booking).where(
            and_(Booking.centre_id == centre_id, Booking.status == BookingStatus.PROCURED)
        )
    )
    procured_items = procured_res.scalars().all()
    procured_quintals = sum(b.quantity_quintals for b in procured_items)

    return {
        "centre": {
            "id": centre.id,
            "code": centre.code,
            "name_en": centre.name_en,
            "name_hi": centre.name_hi,
            "operating_hours": centre.operating_hours
        },
        "ewma_service_time_minutes": round(ewma_minutes, 1),
        "total_waiting": len([i for i in queue_items if i["status"] != BookingStatus.PAYMENT.value]),
        "next_waiting_token": next_waiting,
        "queue": queue_items,
        "metrics": {
            "total_capacity_today": total_capacity,
            "total_booked_today": total_booked,
            "procured_count": len(procured_items),
            "procured_quintals": round(procured_quintals, 1)
        }
    }

@router.post("/call-next/{centre_id}")
async def call_next_token(
    centre_id: int, 
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["staff", "admin"]))
):
    """
    Picks the earliest BOOKED token and marks it ARRIVED.
    """
    _ensure_centre_access(user, centre_id)
    staff_name = user.get("username", "staff_operator")
    
    # Find next BOOKED booking
    stmt = (
        select(Booking, Slot)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(and_(Booking.centre_id == centre_id, Booking.status == BookingStatus.BOOKED))
        .order_by(Slot.date.asc(), Slot.start_time.asc(), Booking.created_at.asc())
    )
    res = await db.execute(stmt)
    row = res.first()
    if not row:
        raise HTTPException(status_code=404, detail="No pending bookings in queue to call.")

    booking, slot = row
    client_ip = request.client.host if request.client else "127.0.0.1"

    updated = await update_booking_status(
        db=db,
        booking_id=booking.id,
        to_status=BookingStatus.ARRIVED.value,
        note="Called by staff operator at main gate",
        is_manual=False,
        updated_by=staff_name,
        ip_address=client_ip
    )

    return {
        "success": True,
        "token_number": updated.token_number,
        "status": updated.status.value,
        "message": f"Token {updated.token_number} called successfully."
    }

@router.post("/update-status/{booking_id}")
async def staff_update_status(
    booking_id: int,
    payload: StatusTransitionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["staff", "admin"]))
):
    target_booking = await db.get(Booking, booking_id)
    if not target_booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    _ensure_centre_access(user, target_booking.centre_id)

    staff_name = user.get("username", "staff_operator")
    client_ip = request.client.host if request.client else "127.0.0.1"

    booking = await update_booking_status(
        db=db,
        booking_id=booking_id,
        to_status=payload.to_status,
        note=payload.note,
        is_manual=payload.is_manual,
        manual_reason=payload.manual_reason,
        updated_by=staff_name,
        ip_address=client_ip
    )

    return {
        "success": True,
        "booking_id": booking.id,
        "token_number": booking.token_number,
        "new_status": booking.status.value,
        "is_manual": payload.is_manual,
        "manual_reason": payload.manual_reason
    }

@router.post("/sync-offline")
async def sync_offline_batch(
    batch: OfflineSyncBatch,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["staff", "admin"]))
):
    """
    Accepts batch updates collected offline in IndexedDB and commits them sequentially.
    """
    _ensure_centre_access(user, batch.centre_id)
    staff_name = user.get("username", "offline_sync_worker")
    client_ip = request.client.host if request.client else "127.0.0.1"
    synced = []
    errors = []

    for item in batch.updates:
        try:
            target_booking = await db.get(Booking, item.booking_id)
            if not target_booking:
                raise HTTPException(status_code=404, detail="Booking not found.")
            _ensure_centre_access(user, target_booking.centre_id)
            note = f"{item.note or ''} [Synced from Offline Cache, logged at {item.client_timestamp}]"
            b = await update_booking_status(
                db=db,
                booking_id=item.booking_id,
                to_status=item.to_status,
                note=note,
                is_manual=True,
                manual_reason=item.manual_reason or "Offline queue entry",
                updated_by=staff_name,
                ip_address=client_ip
            )
            synced.append(b.token_number)
        except Exception as e:
            errors.append({"booking_id": item.booking_id, "error": str(e)})

    return {
        "success": True,
        "total_received": len(batch.updates),
        "synced_tokens": synced,
        "errors": errors
    }

@router.get("/audit-log", dependencies=[Depends(require_role(["staff", "admin"]))])
async def get_audit_log(
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AuditLog).order_by(desc(AuditLog.timestamp)).limit(limit)
    res = await db.execute(stmt)
    logs = res.scalars().all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "user_id": l.user_id,
            "ip_address": l.ip_address,
            "timestamp": l.timestamp.isoformat()
        } for l in logs
    ]
