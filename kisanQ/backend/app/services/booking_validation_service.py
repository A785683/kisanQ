from datetime import date
from typing import Iterable

from fastapi import HTTPException, status

from backend.app.config import settings
from backend.app.models.models import Centre, Slot


def parse_crops(crops_accepted: str) -> list[str]:
    return [c.strip().lower() for c in (crops_accepted or "").split(",") if c.strip()]


def validate_booking_request(*, centre: Centre, slot: Slot, crop: str, quantity_quintals: float, slot_date: date | None = None) -> None:
    if not centre.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected centre is not active.")
    if slot.centre_id != centre.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected slot does not belong to the chosen centre.")

    accepted = parse_crops(centre.crops_accepted)
    if accepted and crop.strip().lower() not in accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Crop '{crop}' is not accepted at this centre.",
        )

    if quantity_quintals < settings.BOOKING_MIN_QUANTITY_QUINTALS or quantity_quintals > settings.BOOKING_MAX_QUANTITY_QUINTALS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quantity must be between {settings.BOOKING_MIN_QUANTITY_QUINTALS} and {settings.BOOKING_MAX_QUANTITY_QUINTALS} quintals.",
        )

    target_date = slot_date or slot.date
    if target_date < date.today():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot book a slot in the past.")

    if slot.booked_count >= slot.total_capacity:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slot is completely full. Please choose another time slot.")
