import json
import logging
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.database import get_redis
from backend.app.models.models import Booking, BookingStatus, Farmer, Slot
from backend.app.services.notify_engine import get_comms_provider
from backend.app.utils.security import decrypt_phone

logger = logging.getLogger("kisanq.queue_eta")

# Default service time per farmer in minutes
DEFAULT_EWMA_SERVICE_TIME = settings.DEFAULT_SERVICE_TIME_MINUTES
ALPHA = settings.EWMA_ALPHA

async def get_centre_ewma(centre_id: int) -> float:
    """Retrieve or initialize current EWMA service time for a centre."""
    r = await get_redis()
    if r:
        val = await r.get(f"centre:{centre_id}:ewma")
        if val is not None:
            try:
                return float(val)
            except ValueError:
                pass
    return DEFAULT_EWMA_SERVICE_TIME

async def update_centre_ewma(centre_id: int, latest_service_minutes: float) -> float:
    """Update EWMA with a new completed service duration."""
    current_ewma = await get_centre_ewma(centre_id)
    # EWMA formula: S_t = alpha * Y_t + (1 - alpha) * S_{t-1}
    new_ewma = (ALPHA * latest_service_minutes) + ((1.0 - ALPHA) * current_ewma)
    # Bound within realistic limits (5 min to 60 min)
    new_ewma = max(5.0, min(60.0, new_ewma))
    
    r = await get_redis()
    if r:
        await r.set(f"centre:{centre_id}:ewma", str(new_ewma))
    return new_ewma

def _count_tokens_ahead(queue_rows: list[tuple[Booking, Slot, Farmer]], idx: int) -> int:
    """Count only bookings ahead that are still waiting, not being actively processed."""
    ahead = 0
    for i in range(idx):
        b = queue_rows[i][0]
        if b.status in {BookingStatus.BOOKED, BookingStatus.ARRIVED}:
            ahead += 1
    return ahead


async def compute_centre_queue(db: AsyncSession, centre_id: int, *, persist: bool = False, send_alerts: bool = False) -> List[Dict[str, Any]]:
    ewma_time = await get_centre_ewma(centre_id)

    active_statuses = [
        BookingStatus.BOOKED,
        BookingStatus.ARRIVED,
        BookingStatus.WEIGHED,
        BookingStatus.QUALITY_CHECK,
    ]

    stmt = (
        select(Booking, Slot, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(
            and_(
                Booking.centre_id == centre_id,
                Booking.status.in_(active_statuses),
                Slot.date >= date.today(),
            )
        )
        .order_by(Slot.date.asc(), Slot.start_time.asc(), Booking.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()
    queue_list: list[dict[str, Any]] = []
    comms = get_comms_provider() if (persist and send_alerts) else None

    for idx, (booking, slot, farmer) in enumerate(rows):
        tokens_ahead = _count_tokens_ahead(rows, idx)
        calculated_eta = round(max(0, tokens_ahead) * ewma_time, 1)

        if persist:
            booking.eta_minutes = calculated_eta
            if (
                send_alerts
                and comms
                and calculated_eta <= settings.ETA_SMS_THRESHOLD_MINUTES
                and not booking.eta_alert_sent
                and booking.status in [BookingStatus.BOOKED, BookingStatus.ARRIVED]
            ):
                booking.eta_alert_sent = True
                try:
                    phone_plain = decrypt_phone(farmer.phone_encrypted)
                    alert_sms = (
                        f"किसानQ महत्वपूर्ण सूचना: आपके टोकन {booking.token_number} का अनुमानित समय अब {int(calculated_eta)} मिनट है। "
                        f"कृपया अपनी बारी के लिए केंद्र के मुख्य प्रवेश द्वार पर तैयार रहें।"
                    )
                    await comms.send_sms(db, phone_plain, alert_sms)
                except Exception:
                    logger.exception("Failed to send ETA alert for booking_id=%s", booking.id)

        queue_list.append(
            {
                "booking_id": booking.id,
                "token_number": booking.token_number,
                "farmer_name": farmer.name,
                "crop": booking.crop,
                "quantity_quintals": booking.quantity_quintals,
                "status": booking.status.value,
                "tokens_ahead": tokens_ahead,
                "eta_minutes": calculated_eta,
                "slot_time": f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}",
            }
        )

    if persist:
        await db.commit()

    r = await get_redis()
    if r:
        cache_key = f"centre:{centre_id}:live_queue"
        try:
            await r.set(cache_key, json.dumps(queue_list), ex=600)
            await r.publish(f"queue_updates:{centre_id}", json.dumps({"centre_id": centre_id, "count": len(queue_list)}))
        except Exception:
            logger.warning("Failed to cache/publish queue snapshot for centre_id=%s", centre_id)

    return queue_list


async def recalculate_centre_queue(db: AsyncSession, centre_id: int) -> List[Dict[str, Any]]:
    """Recalculate queue and persist ETA/alerts. Used by mutation flows."""
    return await compute_centre_queue(db, centre_id, persist=True, send_alerts=True)


async def get_centre_queue_snapshot(db: AsyncSession, centre_id: int) -> List[Dict[str, Any]]:
    """Read-only queue snapshot for GET endpoints."""
    return await compute_centre_queue(db, centre_id, persist=False, send_alerts=False)
