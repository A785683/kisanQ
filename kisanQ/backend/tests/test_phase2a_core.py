from datetime import date, time, timedelta

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models.models import Booking, BookingStatus, Centre, Farmer, Slot, User, UserRole
from backend.app.utils.security import get_password_hash


@pytest_asyncio.fixture
async def isolated_db(tmp_path):
    db_file = tmp_path / "test_phase2a.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as db:
        c = Centre(code="KQ-MP-IND-01", name_en="Indore Mandi", name_hi="?????", state="Madhya Pradesh", district="Indore", operating_hours="08:00 AM - 05:00 PM", crops_accepted="Wheat,Soybean")
        db.add(c); await db.flush()
        db.add(Slot(centre_id=c.id, date=date.today()+timedelta(days=1), start_time=time(10,0), end_time=time(11,0), total_capacity=2, booked_count=0))
        db.add(Slot(centre_id=c.id, date=date.today()+timedelta(days=1), start_time=time(11,0), end_time=time(12,0), total_capacity=2, booked_count=0))
        db.add(User(username="admin", hashed_password=get_password_hash("admin123"), role=UserRole.ADMIN, full_name="Admin"))
        db.add(User(username="staff_indore", hashed_password=get_password_hash("staff123"), role=UserRole.STAFF, centre_id=c.id, full_name="Staff"))
        await db.commit()

    async def override_get_db():
        async with SessionLocal() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield SessionLocal
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


def _login(client, username, password):
    r = client.post("/api/v1/auth/staff-login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_booking_rejects_invalid_crop_and_quantity(isolated_db):
    with TestClient(app) as client:
        bad_crop = client.post("/api/v1/bookings", json={"phone":"9876543210","farmer_name":"A","centre_id":1,"slot_id":1,"crop":"Rice","quantity_quintals":20})
        assert bad_crop.status_code == 400
        bad_qty = client.post("/api/v1/bookings", json={"phone":"9876543210","farmer_name":"A","centre_id":1,"slot_id":1,"crop":"Wheat","quantity_quintals":0})
        assert bad_qty.status_code == 422 or bad_qty.status_code == 400


@pytest.mark.asyncio
async def test_daily_booking_limit_blocks_second_active_booking(isolated_db):
    with TestClient(app) as client:
        payload = {"phone":"9876543211","farmer_name":"Farmer","centre_id":1,"slot_id":1,"crop":"Wheat","quantity_quintals":20}
        r1 = client.post("/api/v1/bookings", json=payload)
        assert r1.status_code == 200, r1.text
        payload2 = dict(payload); payload2["slot_id"] = 2
        r2 = client.post("/api/v1/bookings", json=payload2)
        assert r2.status_code == 409


@pytest.mark.asyncio
async def test_cancel_releases_capacity_and_duplicate_cancel_conflicts(isolated_db):
    with TestClient(app) as client:
        r = client.post("/api/v1/bookings", json={"phone":"9876543212","farmer_name":"Farmer","centre_id":1,"slot_id":1,"crop":"Wheat","quantity_quintals":20})
        assert r.status_code == 200
        booking_id = r.json()["id"]
        token = r.json()["token_number"]
        # cancel via legacy token path
        c1 = client.post(f"/api/v1/bookings/{booking_id}/cancel", params={"token_or_code": token, "phone_last4": "3212"})
        assert c1.status_code == 200, c1.text
        c2 = client.post(f"/api/v1/bookings/{booking_id}/cancel", params={"token_or_code": token, "phone_last4": "3212"})
        assert c2.status_code in (400,409)
    async with isolated_db() as db:
        slot = await db.get(Slot, 1)
        assert slot.booked_count == 0


@pytest.mark.asyncio
async def test_queue_get_is_read_only(isolated_db):
    with TestClient(app) as client:
        r = client.post("/api/v1/bookings", json={"phone":"9876543213","farmer_name":"Farmer","centre_id":1,"slot_id":1,"crop":"Wheat","quantity_quintals":20})
        assert r.status_code == 200
    async with isolated_db() as db:
        b = (await db.execute(select(Booking).where(Booking.id == 1))).scalar_one()
        before_eta = b.eta_minutes
        before_alert = b.eta_alert_sent
    with TestClient(app) as client:
        q = client.get("/api/v1/queue/1/live")
        assert q.status_code == 200
        assert isinstance(q.json(), list)
    async with isolated_db() as db:
        b = (await db.execute(select(Booking).where(Booking.id == 1))).scalar_one()
        assert b.eta_minutes == before_eta
        assert b.eta_alert_sent == before_alert


@pytest.mark.asyncio
async def test_staff_centre_scope_on_capacity_update(isolated_db):
    with TestClient(app) as client:
        # Add second centre/slot and staff scoped to centre 1
        pass
    async with isolated_db() as db:
        c2 = Centre(code="KQ-MP-UJJ-02", name_en="Ujjain", name_hi="??????", state="MP", district="Ujjain", operating_hours="08:00 AM - 05:00 PM", crops_accepted="Wheat")
        db.add(c2); await db.flush()
        db.add(Slot(centre_id=c2.id, date=date.today()+timedelta(days=1), start_time=time(10,0), end_time=time(11,0), total_capacity=5, booked_count=0))
        await db.commit()
    with TestClient(app) as client:
        staff = _login(client, "staff_indore", "staff123")
        # slot 3 belongs to centre 2
        res = client.patch("/api/v1/slots/3/capacity", headers={"Authorization": f"Bearer {staff}"}, json={"total_capacity": 6})
        assert res.status_code == 403
