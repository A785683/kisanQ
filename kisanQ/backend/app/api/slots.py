from typing import List, Optional
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.models.models import Slot, Centre
from backend.app.schemas.schemas import SlotResponse, SlotCapacityUpdate
from backend.app.api.auth import require_role

router = APIRouter(prefix="/slots", tags=["Slots"])

@router.get("", response_model=List[SlotResponse])
async def list_slots_for_date(
    centre_id: int,
    slot_date: Optional[date] = None,
    db: AsyncSession = Depends(get_db)
):
    target_date = slot_date or date.today()
    stmt = (
        select(Slot)
        .where(and_(Slot.centre_id == centre_id, Slot.date == target_date))
        .order_by(Slot.start_time.asc())
    )
    result = await db.execute(stmt)
    slots = result.scalars().all()

    response = []
    for s in slots:
        avail = max(0, s.total_capacity - s.booked_count)
        response.append(
            SlotResponse(
                id=s.id,
                centre_id=s.centre_id,
                date=s.date,
                start_time=s.start_time,
                end_time=s.end_time,
                total_capacity=s.total_capacity,
                booked_count=s.booked_count,
                available_capacity=avail,
                is_full=(avail == 0),
                version=s.version
            )
        )
    return response

@router.get("/calendar")
async def get_slot_calendar(
    centre_id: int,
    days: int = Query(7, ge=1, le=14),
    db: AsyncSession = Depends(get_db)
):
    start = date.today()
    end = start + timedelta(days=days)
    stmt = (
        select(Slot)
        .where(and_(Slot.centre_id == centre_id, Slot.date >= start, Slot.date <= end))
        .order_by(Slot.date.asc(), Slot.start_time.asc())
    )
    result = await db.execute(stmt)
    slots = result.scalars().all()

    calendar_data = {}
    for s in slots:
        d_str = s.date.isoformat()
        if d_str not in calendar_data:
            calendar_data[d_str] = {
                "date": d_str,
                "total_slots": 0,
                "total_capacity": 0,
                "total_booked": 0,
                "available": 0,
                "slots": []
            }
        avail = max(0, s.total_capacity - s.booked_count)
        calendar_data[d_str]["total_slots"] += 1
        calendar_data[d_str]["total_capacity"] += s.total_capacity
        calendar_data[d_str]["total_booked"] += s.booked_count
        calendar_data[d_str]["available"] += avail
        calendar_data[d_str]["slots"].append({
            "id": s.id,
            "time": f"{s.start_time.strftime('%H:%M')} - {s.end_time.strftime('%H:%M')}",
            "capacity": s.total_capacity,
            "booked": s.booked_count,
            "available": avail
        })
    return list(calendar_data.values())

@router.patch("/{slot_id}/capacity", dependencies=[Depends(require_role(["staff", "admin"]))])
async def update_slot_capacity(
    slot_id: int,
    payload: SlotCapacityUpdate,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Slot).where(Slot.id == slot_id)
    result = await db.execute(stmt)
    slot = result.scalar_one_or_none()
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found.")
    
    if payload.total_capacity < slot.booked_count:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot reduce capacity below current booked count ({slot.booked_count})."
        )

    slot.total_capacity = payload.total_capacity
    await db.commit()
    await db.refresh(slot)
    return {
        "success": True,
        "slot_id": slot.id,
        "new_capacity": slot.total_capacity,
        "booked_count": slot.booked_count,
        "available": slot.total_capacity - slot.booked_count
    }
