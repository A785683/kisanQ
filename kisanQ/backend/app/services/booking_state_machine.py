from dataclasses import dataclass

from backend.app.models.models import BookingStatus


@dataclass(frozen=True)
class TransitionResult:
    allowed: bool
    reason: str = ""


# Default safe transitions. Staff/admin manual override may allow limited exceptions.
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    BookingStatus.BOOKED.value: {
        BookingStatus.ARRIVED.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.ARRIVED.value: {
        BookingStatus.WEIGHED.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.WEIGHED.value: {
        BookingStatus.QUALITY_CHECK.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.QUALITY_CHECK.value: {
        BookingStatus.PROCURED.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.PROCURED.value: {
        BookingStatus.PAYMENT.value,
    },
    BookingStatus.PAYMENT.value: set(),
    BookingStatus.CANCELLED.value: set(),
}

TERMINAL_STATUSES = {BookingStatus.CANCELLED.value, BookingStatus.PAYMENT.value}
CAPACITY_CONSUMING_STATUSES = {
    BookingStatus.BOOKED.value,
    BookingStatus.ARRIVED.value,
    BookingStatus.WEIGHED.value,
    BookingStatus.QUALITY_CHECK.value,
}


def can_transition(from_status: str, to_status: str, *, is_manual: bool = False, role: str = "staff") -> TransitionResult:
    if from_status == to_status:
        return TransitionResult(False, "Booking is already in the requested status.")
    if from_status in TERMINAL_STATUSES:
        return TransitionResult(False, f"Cannot transition from terminal status {from_status}.")

    allowed = to_status in ALLOWED_TRANSITIONS.get(from_status, set())
    if allowed:
        return TransitionResult(True)

    # Limited manual override for staff/admin on non-terminal operational states.
    if is_manual and role in {"staff", "admin"} and from_status not in TERMINAL_STATUSES and to_status not in {BookingStatus.BOOKED.value}:
        # Disallow unsafe terminal regressions and cancellation from procured/payment handled above.
        if from_status == BookingStatus.PROCURED.value and to_status == BookingStatus.CANCELLED.value:
            return TransitionResult(False, "Procured bookings cannot be cancelled.")
        if to_status in ALLOWED_TRANSITIONS.get(from_status, set()) or to_status in CAPACITY_CONSUMING_STATUSES | {BookingStatus.CANCELLED.value, BookingStatus.PROCURED.value, BookingStatus.PAYMENT.value}:
            # still only allow forward-ish operational moves except to BOOKED
            forward_order = [
                BookingStatus.BOOKED.value,
                BookingStatus.ARRIVED.value,
                BookingStatus.WEIGHED.value,
                BookingStatus.QUALITY_CHECK.value,
                BookingStatus.PROCURED.value,
                BookingStatus.PAYMENT.value,
            ]
            if to_status == BookingStatus.CANCELLED.value and from_status in CAPACITY_CONSUMING_STATUSES:
                return TransitionResult(True)
            try:
                if forward_order.index(to_status) >= forward_order.index(from_status):
                    return TransitionResult(True)
            except ValueError:
                pass

    return TransitionResult(False, f"Invalid status transition: {from_status} -> {to_status}.")
