from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.models.models import Centre, Slot


def _parse_operating_hours(operating_hours: str | None) -> tuple[int, int]:
    """Parse strings like '08:00 AM - 05:30 PM'; fallback to 08:00-17:00."""
    if not operating_hours:
        return 8, 17
    try:
        parts = [p.strip() for p in operating_hours.replace("–", "-").split("-")]
        if len(parts) != 2:
            return 8, 17
        start = datetime.strptime(parts[0], "%I:%M %p").hour
        end = datetime.strptime(parts[1], "%I:%M %p").hour
        if end <= start:
            return 8, 17
        # keep within reasonable mandi hours
        start = max(6, min(start, 12))
        end = max(start + 4, min(end, 20))
        return start, end
    except Exception:
        return 8, 17


async def ensure_rolling_slots(
    db: AsyncSession,
    *,
    days: int | None = None,
    centre_id: int | None = None,
    default_capacity: int | None = None,
) -> dict[str, int]:
    horizon = days or settings.SLOT_GENERATION_DAYS
    cap = default_capacity or settings.SLOT_DEFAULT_CAPACITY
    start_date = date.today()
    end_date = start_date + timedelta(days=horizon - 1)

    stmt = select(Centre).where(Centre.is_active.is_(True))
    if centre_id is not None:
        stmt = stmt.where(Centre.id == centre_id)
    centres = (await db.execute(stmt)).scalars().all()

    created = 0
    for centre in centres:
        start_hour, end_hour = _parse_operating_hours(centre.operating_hours)
        existing = (
            await db.execute(
                select(Slot.date, Slot.start_time).where(
                    Slot.centre_id == centre.id,
                    Slot.date >= start_date,
                    Slot.date <= end_date,
                )
            )
        ).all()
        existing_keys = {(d, st) for d, st in existing}

        for offset in range(horizon):
            slot_date = start_date + timedelta(days=offset)
            for hour in range(start_hour, end_hour):
                st = datetime.strptime(f"{hour:02d}:00", "%H:%M").time()
                key = (slot_date, st)
                if key in existing_keys:
                    continue
                et = datetime.strptime(f"{hour + 1:02d}:00", "%H:%M").time()
                db.add(
                    Slot(
                        centre_id=centre.id,
                        date=slot_date,
                        start_time=st,
                        end_time=et,
                        total_capacity=cap,
                        booked_count=0,
                    )
                )
                existing_keys.add(key)
                created += 1

    if created:
        await db.commit()
    return {"centres": len(centres), "slots_created": created, "days": horizon}
