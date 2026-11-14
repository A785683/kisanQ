import json
import logging
from datetime import datetime, date, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.config import settings
from backend.app.models.models import Booking, Slot, Centre, Farmer, StatusEvent, BookingStatus
from backend.app.database import get_redis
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

async def recalculate_centre_queue(db: AsyncSession, centre_id: int) -> List[Dict[str, Any]]:
    """
    Recalculates ETA for all active bookings at a centre.
    Caches results in Redis and triggers SMS alerts when ETA < 60 min (de-duplicated).
    """
    ewma_time = await get_centre_ewma(centre_id)
    
    # Active statuses waiting or being processed
    active_statuses = [
        BookingStatus.BOOKED,
        BookingStatus.ARRIVED,
        BookingStatus.WEIGHED,
        BookingStatus.QUALITY_CHECK
    ]

    # Fetch active bookings for this centre ordered by created_at / arrival
    stmt = (
        select(Booking, Slot, Farmer)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .where(
            and_(
                Booking.centre_id == centre_id,
                Booking.status.in_(active_statuses),
                Slot.date >= date.today()
            )
        )
        .order_by(Slot.date.asc(), Slot.start_time.asc(), Booking.created_at.asc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    queue_list = []
    comms = get_comms_provider()

    for idx, (booking, slot, farmer) in enumerate(rows):
        tokens_ahead = idx
        calculated_eta = round(tokens_ahead * ewma_time, 1)

        # Update booking in DB
        booking.eta_minutes = calculated_eta
        
        # Check if ETA dropped below threshold (60 min) and alert hasn't been sent yet
        if calculated_eta <= settings.ETA_SMS_THRESHOLD_MINUTES and not booking.eta_alert_sent and booking.status in [BookingStatus.BOOKED, BookingStatus.ARRIVED]:
            booking.eta_alert_sent = True
            phone_plain = decrypt_phone(farmer.phone_encrypted)
            alert_sms = (
                f"किसानQ महत्वपूर्ण सूचना: आपके टोकन {booking.token_number} का अनुमानित समय अब {int(calculated_eta)} मिनट है। "
                f"कृपया अपनी बारी के लिए केंद्र के मुख्य प्रवेश द्वार पर तैयार रहें।"
            )
            await comms.send_sms(db, phone_plain, alert_sms)
            logger.info("Sent ETA threshold alert (< 60m) to %s for token %s", booking.token_number, phone_plain)

        item = {
            "booking_id": booking.id,
            "token_number": booking.token_number,
            "farmer_name": farmer.name,
            "crop": booking.crop,
            "quantity_quintals": booking.quantity_quintals,
            "status": booking.status.value,
            "tokens_ahead": tokens_ahead,
            "eta_minutes": calculated_eta,
            "slot_time": f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}"
        }
        queue_list.append(item)

    await db.commit()

    # Cache queue snapshot in Redis
    r = await get_redis()
    if r:
        cache_key = f"centre:{centre_id}:live_queue"
        await r.set(cache_key, json.dumps(queue_list), ex=600)
        # Pub/Sub publish live update
        await r.publish(f"queue_updates:{centre_id}", json.dumps({"centre_id": centre_id, "count": len(queue_list)}))

    return queue_list
