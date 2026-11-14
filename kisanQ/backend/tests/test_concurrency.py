import asyncio
import pytest
from datetime import date, time
from sqlalchemy import select
from fastapi import HTTPException
from backend.app.database import AsyncSessionLocal, Base, engine
from backend.app.models.models import Centre, Slot, Booking
from backend.app.services.slot_service import book_slot_atomic

@pytest.mark.asyncio
async def test_50_concurrent_bookings_on_capacity_10():
    """
    Automated Concurrency Test:
    50 simultaneous booking requests on a slot with capacity 10.
    Expectation: Exactly 10 succeed, exactly 40 fail with 409 Conflict.
    Zero double bookings.
    """
    # Initialize schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Setup a test centre and slot with capacity 10
    async with AsyncSessionLocal() as db:
        import time as pytime
        unique_code = f"KQ-TEST-CONC-{int(pytime.time() * 1000)}"
        centre = Centre(
            code=unique_code,
            name_en="Concurrency Test Yard",
            name_hi="समवर्ती परीक्षण यार्ड",
            state="Madhya Pradesh",
            district="Indore",
            operating_hours="09:00 AM - 05:00 PM",
            crops_accepted="Wheat,Soybean"
        )
        db.add(centre)
        await db.commit()
        await db.refresh(centre)

        # Create slot with strict capacity 10 and 0 booked_count
        test_slot = Slot(
            centre_id=centre.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(11, 0),
            total_capacity=10,
            booked_count=0,
            version=1
        )
        db.add(test_slot)
        await db.commit()
        await db.refresh(test_slot)
        slot_id = test_slot.id

    # Worker function to perform one booking request in its own session
    async def make_booking_attempt(farmer_index: int):
        phone = f"91000{farmer_index:05d}"
        farmer_name = f"Concurrent Farmer {farmer_index}"
        async with AsyncSessionLocal() as session:
            try:
                booking = await book_slot_atomic(
                    db=session,
                    slot_id=slot_id,
                    farmer_name=farmer_name,
                    phone=phone,
                    crop="Wheat",
                    quantity_quintals=25.0,
                    user_id=f"worker_{farmer_index}"
                )
                return {"status": "SUCCESS", "token": booking.token_number}
            except HTTPException as exc:
                return {"status": "FAILED", "code": exc.status_code, "detail": exc.detail}
            except Exception as e:
                return {"status": "ERROR", "error": str(e)}

    # Fire 50 simultaneous booking tasks
    tasks = [make_booking_attempt(i) for i in range(50)]
    results = await asyncio.gather(*tasks)

    successes = [r for r in results if r["status"] == "SUCCESS"]
    conflicts = [r for r in results if r["status"] == "FAILED" and r.get("code") == 409]

    print(f"\n[CONCURRENCY TEST RESULT] Total: {len(results)} | Succeeded: {len(successes)} | 409 Slot Full: {len(conflicts)}")

    # Strict Assertions:
    # 1. Exactly 10 succeed
    assert len(successes) == 10, f"Expected exactly 10 successes, but got {len(successes)}"
    
    # 2. Exactly 40 get clean slot full 409 Conflict
    assert len(conflicts) == 40, f"Expected exactly 40 conflicts (409), but got {len(conflicts)}"

    # 3. Verify in database: booked_count must be exactly 10, total bookings in DB for slot must be 10
    async with AsyncSessionLocal() as db:
        updated_slot = await db.get(Slot, slot_id)
        assert updated_slot.booked_count == 10, f"Slot booked_count was {updated_slot.booked_count}, expected 10"

        bookings_res = await db.execute(select(Booking).where(Booking.slot_id == slot_id))
        total_db_bookings = len(bookings_res.scalars().all())
        assert total_db_bookings == 10, f"Total bookings in DB was {total_db_bookings}, expected 10"
