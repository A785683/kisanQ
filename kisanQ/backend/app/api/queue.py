from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.services.queue_eta_service import recalculate_centre_queue, get_centre_ewma
from backend.app.schemas.schemas import QueueItemResponse

router = APIRouter(prefix="/queue", tags=["Queue"])

@router.get("/{centre_id}/live", response_model=List[QueueItemResponse])
async def get_live_queue(centre_id: int, db: AsyncSession = Depends(get_db)):
    queue_data = await recalculate_centre_queue(db, centre_id)
    return queue_data

@router.get("/{centre_id}/ewma")
async def get_ewma_stats(centre_id: int):
    ewma_val = await get_centre_ewma(centre_id)
    return {
        "centre_id": centre_id,
        "current_ewma_minutes": round(ewma_val, 1),
        "alpha": 0.3,
        "status": "HEALTHY"
    }
