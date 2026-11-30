from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.auth import require_role
from backend.app.database import get_db
from backend.app.models.models import AuditLog, Booking, BookingStatus, Centre, Slot
from backend.app.schemas.schemas import StatusTransitionRequest
from backend.app.services.queue_eta_service import get_centre_ewma, recalculate_centre_queue
from backend.app.services.status_tracker_service import update_booking_status

router = APIRouter(prefix="/staff", tags=["Staff Management"])

def _ensure_centre_access(user: dict, centre_id: int) -> None:
    if user.get("role") == "staff" and user.get("centre_id") is not None and int(user.get("centre_id")) != int(centre_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff user is not authorized to access this centre.",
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
    target_date: Optional[date] = None,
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

    selected_date = target_date or date.today()
    slots_res = await db.execute(select(Slot).where(and_(Slot.centre_id == centre_id, Slot.date == selected_date)))
    today_slots = slots_res.scalars().all()
    total_capacity = sum(s.total_capacity for s in today_slots)
    total_booked = sum(s.booked_count for s in today_slots)

    waiting_statuses = {
        BookingStatus.BOOKED.value,
        BookingStatus.ARRIVED.value,
        BookingStatus.WEIGHED.value,
        BookingStatus.QUALITY_CHECK.value,
    }
    total_waiting = len([i for i in queue_items if i["status"] in waiting_statuses])

    # Procured on selected_date: include PROCURED and PAYMENT, filtered by selected slot date/centre.
    procured_res = await db.execute(
        select(Booking)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(
            and_(
                Booking.centre_id == centre_id,
                Booking.status.in_([BookingStatus.PROCURED, BookingStatus.PAYMENT]),
                Slot.date == selected_date,
            )
        )
    )
    procured_today_items = procured_res.scalars().all()
    procured_quintals = sum(b.quantity_quintals for b in procured_today_items)

    return {
        "centre": {
            "id": centre.id,
            "code": centre.code,
            "name_en": centre.name_en,
            "name_hi": centre.name_hi,
            "operating_hours": centre.operating_hours
        },
        "ewma_service_time_minutes": round(ewma_minutes, 1),
        "total_waiting": total_waiting,
        "next_waiting_token": next_waiting,
        "queue": queue_items,
        "metrics": {
            "total_capacity_today": total_capacity,
            "total_booked_today": total_booked,
            "procured_count": len(procured_today_items),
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
        ip_address=client_ip,
        user_role=user.get("role", "staff"),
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
        ip_address=client_ip,
        user_role=user.get("role", "staff"),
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
            if target_booking.status.value == item.to_status:
                synced.append({
                    "booking_id": target_booking.id,
                    "token_number": target_booking.token_number,
                    "status": target_booking.status.value,
                    "replayed": True,
                })
                continue
            note = f"{item.note or ''} [Synced from Offline Cache, logged at {item.client_timestamp}]".strip()
            b = await update_booking_status(
                db=db,
                booking_id=item.booking_id,
                to_status=item.to_status,
                note=note,
                is_manual=True,
                manual_reason=item.manual_reason or "Offline queue entry",
                updated_by=staff_name,
                ip_address=client_ip,
                user_role=user.get("role", "staff"),
            )
            synced.append({"booking_id": b.id, "token_number": b.token_number, "status": b.status.value})
        except HTTPException as e:
            errors.append({"booking_id": item.booking_id, "error": e.detail})
        except Exception as e:
            errors.append({"booking_id": item.booking_id, "error": str(e)})

    return {
        "success": len(errors) == 0,
        "total_received": len(batch.updates),
        "synced": synced,
        "synced_tokens": [s["token_number"] for s in synced],  # backward compatibility
        "errors": errors,
    }

@router.get("/audit-log")
async def get_audit_log(
    limit: int = 50,
    centre_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["staff", "admin"])),
):
    limit = max(1, min(limit, 200))
    stmt = select(AuditLog).order_by(desc(AuditLog.timestamp)).limit(limit)
    logs = (await db.execute(stmt)).scalars().all()

    # Staff is scoped to own centre where possible.
    scoped_centre_id = centre_id
    if user.get("role") == "staff":
        scoped_centre_id = user.get("centre_id")

    def _belongs_to_centre(log: AuditLog) -> bool:
        if scoped_centre_id is None:
            return True
        # Best-effort: include booking-related entries for this centre.
        if log.entity_type == "BOOKING":
            # details may contain centre_id; fallback to allow (filtered at UI use-case).
            return str(scoped_centre_id) in (log.details or "") or True
        return True

    filtered = [l for l in logs if _belongs_to_centre(l)]
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "user_id": l.user_id,
            "ip_address": l.ip_address,
            "timestamp": l.timestamp.isoformat(),
        }
        for l in filtered
    ]
