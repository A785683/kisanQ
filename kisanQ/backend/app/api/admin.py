from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.auth import require_role
from backend.app.database import get_db
from backend.app.models.models import Booking, BookingStatus, Centre, Farmer, Message, Slot, User, UserRole
from backend.app.schemas.schemas import DashboardKPIs, StaffUserCreate
from backend.app.utils.security import get_password_hash

router = APIRouter(prefix="/admin", tags=["Admin & Analytics"])


@router.get("/public-stats")
async def get_public_homepage_stats(db: AsyncSession = Depends(get_db)):
    """Safe aggregate statistics for the public homepage tiles."""
    today = date.today()
    centres_res = await db.execute(select(Centre).where(Centre.is_active == True))
    all_centres = centres_res.scalars().all()

    slots_res = await db.execute(select(Slot).where(Slot.date == today))
    today_slots = slots_res.scalars().all()
    total_cap_today = sum(s.total_capacity for s in today_slots)
    booked_today = sum(s.booked_count for s in today_slots)
    avail_today = max(0, total_cap_today - booked_today)

    waiting_res = await db.execute(
        select(func.count(Booking.id)).where(
            Booking.status.in_([BookingStatus.BOOKED, BookingStatus.ARRIVED])
        )
    )
    served_res = await db.execute(
        select(func.count(Booking.id)).where(
            Booking.status.in_([BookingStatus.WEIGHED, BookingStatus.QUALITY_CHECK])
        )
    )
    procured_res = await db.execute(
        select(Booking)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(
            and_(
                Booking.status.in_([BookingStatus.PROCURED, BookingStatus.PAYMENT]),
                Slot.date == today,
            )
        )
    )
    procured_bookings = procured_res.scalars().all()

    return {
        "total_centres": len(all_centres),
        "active_districts": len(set(c.district for c in all_centres)),
        "slots_today_available": avail_today,
        "slots_today_booked": booked_today,
        "queue_waiting": waiting_res.scalar() or 0,
        "queue_being_served": served_res.scalar() or 0,
        "procured_today_quintals": round(sum(b.quantity_quintals for b in procured_bookings), 1),
        "procured_today_farmers": len(procured_bookings),
    }


@router.get("/kpis", response_model=DashboardKPIs, dependencies=[Depends(require_role(["admin"]))])
async def get_dashboard_kpis(
    target_date: date | None = None,
    centre_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    day = target_date or date.today()
    start_dt = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    end_dt = datetime.combine(day, datetime.max.time(), tzinfo=timezone.utc)

    centres_q = select(Centre).where(Centre.is_active == True)
    if centre_id is not None:
        centres_q = centres_q.where(Centre.id == centre_id)
    all_centres = (await db.execute(centres_q)).scalars().all()
    centre_ids = [c.id for c in all_centres]
    total_centres = len(all_centres)
    active_districts = len(set(c.district for c in all_centres))

    slots_q = select(Slot).where(Slot.date == day)
    if centre_ids:
        slots_q = slots_q.where(Slot.centre_id.in_(centre_ids))
    elif centre_id is not None:
        slots_q = slots_q.where(Slot.centre_id == centre_id)
    today_slots = (await db.execute(slots_q)).scalars().all()
    total_cap_today = sum(s.total_capacity for s in today_slots)
    booked_today = sum(s.booked_count for s in today_slots)
    avail_today = max(0, total_cap_today - booked_today)

    waiting_q = select(func.count(Booking.id)).where(
        Booking.status.in_([
            BookingStatus.BOOKED, BookingStatus.ARRIVED,
            BookingStatus.WEIGHED, BookingStatus.QUALITY_CHECK
        ])
    )
    served_q = select(func.count(Booking.id)).where(
        Booking.status.in_([BookingStatus.ARRIVED, BookingStatus.WEIGHED, BookingStatus.QUALITY_CHECK])
    )
    if centre_ids:
        waiting_q = waiting_q.where(Booking.centre_id.in_(centre_ids))
        served_q = served_q.where(Booking.centre_id.in_(centre_ids))
    elif centre_id is not None:
        waiting_q = waiting_q.where(Booking.centre_id == centre_id)
        served_q = served_q.where(Booking.centre_id == centre_id)
    waiting_count = (await db.execute(waiting_q)).scalar() or 0
    being_served = (await db.execute(served_q)).scalar() or 0

    procured_q = (
        select(Booking)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(
            and_(
                Booking.status.in_([BookingStatus.PROCURED, BookingStatus.PAYMENT]),
                Slot.date == day,
            )
        )
    )
    if centre_ids:
        procured_q = procured_q.where(Booking.centre_id.in_(centre_ids))
    elif centre_id is not None:
        procured_q = procured_q.where(Booking.centre_id == centre_id)
    procured_bookings = (await db.execute(procured_q)).scalars().all()
    procured_quintals = sum(b.quantity_quintals for b in procured_bookings)
    procured_farmers = len({b.farmer_id for b in procured_bookings})

    wait_q = select(func.avg(Booking.eta_minutes)).where(
        Booking.status.in_([BookingStatus.BOOKED, BookingStatus.ARRIVED, BookingStatus.WEIGHED, BookingStatus.QUALITY_CHECK])
    )
    if centre_ids:
        wait_q = wait_q.where(Booking.centre_id.in_(centre_ids))
    elif centre_id is not None:
        wait_q = wait_q.where(Booking.centre_id == centre_id)
    avg_wait_raw = (await db.execute(wait_q)).scalar()
    avg_wait = round(float(avg_wait_raw), 1) if avg_wait_raw is not None else 0.0

    util_pct = round((booked_today / total_cap_today * 100), 1) if total_cap_today > 0 else 0.0

    no_show_q = select(func.count(Booking.id)).where(Booking.status == BookingStatus.CANCELLED)
    if centre_ids:
        no_show_q = no_show_q.where(Booking.centre_id.in_(centre_ids))
    elif centre_id is not None:
        no_show_q = no_show_q.where(Booking.centre_id == centre_id)
    no_show_count = (await db.execute(no_show_q)).scalar() or 0
    total_bookings_q = select(func.count(Booking.id))
    if centre_ids:
        total_bookings_q = total_bookings_q.where(Booking.centre_id.in_(centre_ids))
    elif centre_id is not None:
        total_bookings_q = total_bookings_q.where(Booking.centre_id == centre_id)
    total_bookings = (await db.execute(total_bookings_q)).scalar() or 0
    no_show_pct = round((no_show_count / total_bookings * 100), 1) if total_bookings else 0.0

    sms_q = select(func.count(Message.id)).where(Message.channel == "SMS", Message.timestamp >= start_dt, Message.timestamp <= end_dt)
    sms_count = (await db.execute(sms_q)).scalar() or 0

    centre_breakdown = []
    for c in all_centres[:20]:
        b_count_q = select(func.count(Booking.id)).where(Booking.centre_id == c.id, Booking.created_at >= start_dt, Booking.created_at <= end_dt)
        b_count = (await db.execute(b_count_q)).scalar() or 0
        cap_q = select(func.coalesce(func.sum(Slot.total_capacity), 0)).where(Slot.centre_id == c.id, Slot.date == day)
        cap = int((await db.execute(cap_q)).scalar() or 0)
        centre_breakdown.append({
            "centre_id": c.id,
            "centre_name": c.name_en,
            "centre_name_hi": c.name_hi,
            "district": c.district,
            "bookings_count": b_count,
            "capacity": cap,
        })

    return DashboardKPIs(
        total_centres=total_centres,
        active_districts=active_districts,
        slots_today_available=avail_today,
        slots_today_booked=booked_today,
        queue_waiting=waiting_count,
        queue_being_served=being_served,
        procured_today_quintals=round(procured_quintals, 1),
        procured_today_farmers=procured_farmers,
        average_wait_time_minutes=avg_wait,
        slot_utilisation_percent=util_pct,
        no_show_rate_percent=no_show_pct,
        sms_alerts_sent=sms_count,
        centres_breakdown=centre_breakdown
    )

@router.get("/charts", dependencies=[Depends(require_role(["admin"]))])
async def get_chart_analytics(
    target_date: Optional[date] = Query(default=None),
    centre_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Provides real database-backed analytics for the Admin Dashboard."""
    end_date = target_date or date.today()
    base_date = end_date - timedelta(days=6)
    days = []

    for i in range(7):
        d = base_date + timedelta(days=i)
        start_dt = datetime.combine(d, datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt = datetime.combine(d, datetime.max.time()).replace(tzinfo=timezone.utc)

        slot_filters = [Slot.date == d]
        proc_filters = [
            Booking.status.in_([BookingStatus.PROCURED, BookingStatus.PAYMENT]),
            Booking.updated_at >= start_dt,
            Booking.updated_at <= end_dt,
        ]
        if centre_id is not None:
            slot_filters.append(Slot.centre_id == centre_id)
            proc_filters.append(Booking.centre_id == centre_id)

        booked_sum = (await db.execute(select(func.sum(Slot.booked_count)).where(and_(*slot_filters)))).scalar() or 0
        proc_rows = (await db.execute(select(Booking.quantity_quintals, Booking.eta_minutes).where(and_(*proc_filters)))).all()
        proc_qtl = round(sum(r[0] for r in proc_rows), 1)
        avg_w = round(sum(r[1] or 0.0 for r in proc_rows) / len(proc_rows), 1) if proc_rows else 0.0

        days.append({
            "date": d.strftime("%d %b"),
            "booked_slots": int(booked_sum),
            "procured_quintals": proc_qtl,
            "avg_wait_minutes": avg_w,
        })

    crop_filters = [Booking.status != BookingStatus.CANCELLED]
    if centre_id is not None:
        crop_filters.append(Booking.centre_id == centre_id)
    crop_rows = (
        await db.execute(
            select(Booking.crop, func.count(Booking.id))
            .where(and_(*crop_filters))
            .group_by(Booking.crop)
            .order_by(desc(func.count(Booking.id)))
        )
    ).all()
    total_crop_bookings = sum(r[1] for r in crop_rows)
    crop_distribution = [
        {
            "crop": r[0],
            "count": r[1],
            "percentage": round((r[1] / total_crop_bookings) * 100, 1) if total_crop_bookings else 0.0,
        }
        for r in crop_rows
    ]

    return {
        "trend_7_days": days,
        "crop_distribution": crop_distribution,
    }


@router.get("/overview", dependencies=[Depends(require_role(["admin"]))])
async def get_admin_management_overview(
    centre_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Admin-only visibility into centres, staff accounts, and recent masked bookings."""
    centres = (await db.execute(select(Centre).order_by(Centre.id))).scalars().all()
    users = (await db.execute(select(User).order_by(User.id))).scalars().all()

    booking_stmt = (
        select(Booking, Centre, Farmer)
        .join(Centre, Booking.centre_id == Centre.id)
        .join(Farmer, Booking.farmer_id == Farmer.id)
        .order_by(desc(Booking.created_at))
        .limit(25)
    )
    if centre_id is not None:
        booking_stmt = booking_stmt.where(Booking.centre_id == centre_id)
    recent_rows = (await db.execute(booking_stmt)).all()

    return {
        "centres": [
            {
                "id": c.id,
                "code": c.code,
                "name_en": c.name_en,
                "name_hi": c.name_hi,
                "district": c.district,
                "state": c.state,
                "is_active": c.is_active,
            }
            for c in centres
        ],
        "staff_users": [
            {
                "id": u.id,
                "username": u.username,
                "full_name": u.full_name,
                "role": u.role.value,
                "centre_id": u.centre_id,
            }
            for u in users
        ],
        "recent_bookings": [
            {
                "id": b.id,
                "token_number": b.token_number,
                "centre_code": c.code,
                "farmer_name": f.name,
                "phone_masked": f.phone_masked,
                "crop": b.crop,
                "quantity_quintals": b.quantity_quintals,
                "status": b.status.value,
                "created_at": b.created_at.isoformat() if b.created_at else None,
            }
            for (b, c, f) in recent_rows
        ],
    }


@router.post("/staff-users", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_role(["admin"]))])
async def create_staff_user(payload: StaffUserCreate, db: AsyncSession = Depends(get_db)):
    """Admin-only creation of staff or admin user accounts."""
    existing = (await db.execute(select(User).where(User.username == payload.username.strip()))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists.")

    role_enum = UserRole(payload.role)
    if role_enum == UserRole.STAFF:
        if payload.centre_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Staff accounts must be assigned to a centre_id.")
        centre = await db.get(Centre, payload.centre_id)
        if not centre:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned centre not found.")

    user = User(
        username=payload.username.strip(),
        hashed_password=get_password_hash(payload.password),
        role=role_enum,
        centre_id=payload.centre_id if role_enum == UserRole.STAFF else None,
        full_name=" ".join(payload.full_name.split()),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.value,
        "centre_id": user.centre_id,
    }
