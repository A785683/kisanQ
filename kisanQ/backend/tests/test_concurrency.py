import asyncio
import os
import tempfile
from datetime import date, time

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import backend.app.database as app_db
from backend.app.models.models import Booking, Centre, Slot
from backend.app.services.slot_service import book_slot_atomic


@pytest_asyncio.fixture()
async def isolated_db(monkeypatch):
    fd, path = tempfile.mkstemp(prefix="kisanq_test_", suffix=".db")
    os.close(fd)
    url = f"sqlite+aiosqlite:///{path.replace('\\', '/')}"
    engine = create_async_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    from sqlalchemy import event

    @event.listens_for(engine.sync_engine, "connect")
    def _set_pragma(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        try:
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA busy_timeout=10000")
        finally:
            cur.close()

    SessionLocal = async_sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

    monkeypatch.setattr(app_db, "engine", engine)
    monkeypatch.setattr(app_db, "AsyncSessionLocal", SessionLocal)
    # slot_service imported engine at module import time
    import backend.app.services.slot_service as slot_service
    monkeypatch.setattr(slot_service, "engine", engine)

    async with engine.begin() as conn:
        from backend.app.database import Base
        await conn.run_sync(Base.metadata.create_all)

    try:
        yield SessionLocal
    finally:
        await engine.dispose()
        try:
            os.remove(path)
        except OSError:
            pass


@pytest.mark.asyncio
async def test_50_concurrent_bookings_on_capacity_10(isolated_db):
    AsyncSessionLocal = isolated_db
    async with AsyncSessionLocal() as db:
        centre = Centre(
            code="KQ-TEST-CONC-ISO",
            name_en="Concurrency Test Yard",
            name_hi="??????? ??????? ?????",
            state="Madhya Pradesh",
            district="Indore",
            operating_hours="09:00 AM - 05:00 PM",
            crops_accepted="Wheat,Soybean",
        )
        db.add(centre)
        await db.commit()
        await db.refresh(centre)

        test_slot = Slot(
            centre_id=centre.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(11, 0),
            total_capacity=10,
            booked_count=0,
            version=1,
        )
        db.add(test_slot)
        await db.commit()
        await db.refresh(test_slot)
        slot_id = test_slot.id

    async def make_booking_attempt(farmer_index: int):
        phone = f"91000{farmer_index:05d}"
        async with AsyncSessionLocal() as session:
            try:
                booking = await book_slot_atomic(
                    db=session,
                    slot_id=slot_id,
                    farmer_name=f"Concurrent Farmer {farmer_index}",
                    phone=phone,
                    crop="Wheat",
                    quantity_quintals=25.0,
                    user_id=f"worker_{farmer_index}",
                )
                return {"status": "SUCCESS", "token": booking.token_number}
            except HTTPException as exc:
                return {"status": "FAILED", "code": exc.status_code, "detail": exc.detail}
            except Exception as e:
                return {"status": "ERROR", "error": str(e)}

    results = await asyncio.gather(*[make_booking_attempt(i) for i in range(50)])
    successes = [r for r in results if r["status"] == "SUCCESS"]
    conflicts = [r for r in results if r["status"] == "FAILED" and r.get("code") == 409]

    assert len(successes) == 10, f"Expected 10 successes, got {len(successes)}: {results[:3]}"
    assert len(conflicts) == 40, f"Expected 40 conflicts, got {len(conflicts)}: {results[:3]}"

    async with AsyncSessionLocal() as db:
        updated_slot = await db.get(Slot, slot_id)
        assert updated_slot.booked_count == 10
        total_db_bookings = len((await db.execute(select(Booking).where(Booking.slot_id == slot_id))).scalars().all())
        assert total_db_bookings == 10
