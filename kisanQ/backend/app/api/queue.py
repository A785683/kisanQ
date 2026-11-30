from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.schemas.schemas import QueueItemResponse
from backend.app.services.queue_eta_service import get_centre_ewma, get_centre_queue_snapshot

router = APIRouter(prefix="/queue", tags=["Queue"])


@router.get("/{centre_id}/live", response_model=List[QueueItemResponse])
async def get_live_queue(centre_id: int, db: AsyncSession = Depends(get_db)):
    # Read-only snapshot: no booking mutations, no SMS side effects.
    return await get_centre_queue_snapshot(db, centre_id)

@router.get("/{centre_id}/ewma")
async def get_ewma_stats(centre_id: int):
    ewma_val = await get_centre_ewma(centre_id)
    return {
        "centre_id": centre_id,
        "current_ewma_minutes": round(ewma_val, 1),
        "alpha": 0.3,
        "status": "HEALTHY"
    }
