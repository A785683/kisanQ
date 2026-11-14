from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.models.models import Centre, Slot
from backend.app.schemas.schemas import CentreResponse

router = APIRouter(prefix="/centres", tags=["Centres"])

@router.get("", response_model=List[CentreResponse])
async def list_centres(
    state: Optional[str] = None,
    district: Optional[str] = None,
    crop: Optional[str] = None,
    slots_available: Optional[bool] = None,
    target_date: Optional[date] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Centre).where(Centre.is_active == True)

    if state:
        query = query.where(Centre.state.ilike(f"%{state}%"))
    if district:
        query = query.where(Centre.district.ilike(f"%{district}%"))
    if crop:
        query = query.where(Centre.crops_accepted.ilike(f"%{crop}%"))

    result = await db.execute(query.order_by(Centre.state, Centre.district, Centre.name_en))
    centres = result.scalars().all()

    # Filter by slot availability if requested
    if slots_available or target_date:
        filter_date = target_date or date.today()
        filtered = []
        for c in centres:
            slot_res = await db.execute(
                select(func.sum(Slot.total_capacity - Slot.booked_count)).where(
                    and_(Slot.centre_id == c.id, Slot.date == filter_date)
                )
            )
            avail = slot_res.scalar() or 0
            if (not slots_available) or (avail > 0):
                filtered.append(c)
        return filtered

    return centres

@router.get("/by-state")
async def get_centres_by_state(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Centre.state, func.count(Centre.id).label("centre_count"))
        .where(Centre.is_active == True)
        .group_by(Centre.state)
        .order_by(Centre.state)
    )
    rows = result.all()
    return [{"state": r[0], "centre_count": r[1]} for r in rows]

@router.get("/{centre_id}", response_model=CentreResponse)
async def get_centre(centre_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Centre).where(Centre.id == centre_id))
    centre = result.scalar_one_or_none()
    if not centre:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Centre not found.")
    return centre
