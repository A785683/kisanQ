from datetime import date, time
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.models.models import Centre, Slot, User, UserRole
from backend.app.utils.security import get_password_hash


@pytest_asyncio.fixture
async def test_session_factory(tmp_path):
    db_file = tmp_path / "test_phase1.db"
    test_engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async with factory() as db:
        c1 = Centre(
            code="KQ-MP-IND-01",
            name_en="Indore Mandi",
            name_hi="इंदौर मंडी",
            state="Madhya Pradesh",
            district="Indore",
            operating_hours="08:00 AM - 05:00 PM",
            crops_accepted="Wheat,Soybean",
        )
        c2 = Centre(
            code="KQ-MP-UJJ-02",
            name_en="Ujjain Mandi",
            name_hi="उज्जैन मंडी",
            state="Madhya Pradesh",
            district="Ujjain",
            operating_hours="08:00 AM - 05:00 PM",
            crops_accepted="Wheat,Gram",
        )
        db.add_all([c1, c2])
        await db.flush()

        s1 = Slot(
            centre_id=c1.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(12, 0),
            total_capacity=10,
            booked_count=0,
        )
        s2 = Slot(
            centre_id=c2.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(12, 0),
            total_capacity=10,
            booked_count=0,
        )
        staff_user = User(
            username="staff_indore",
            hashed_password=get_password_hash("staff123"),
            role=UserRole.STAFF,
            centre_id=c1.id,
            full_name="Indore Staff",
        )
        admin_user = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            role=UserRole.ADMIN,
            centre_id=None,
            full_name="Admin User",
        )
        db.add_all([s1, s2, staff_user, admin_user])
        await db.commit()

    async def override_get_db():
        async with factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield factory
    finally:
        app.dependency_overrides.clear()
        await test_engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/staff-login",
        json={"username": username, "password": password},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.mark.asyncio
async def test_booking_appears_on_staff_board_and_multi_centre_auth(test_session_factory):
    with TestClient(app) as client:
        staff_token = _login(client, "staff_indore", "staff123")
        admin_token = _login(client, "admin", "admin123")

        # Unauthenticated board access is rejected
        unauth = client.get("/api/v1/staff/board/1")
        assert unauth.status_code == 403

        # Create booking at Centre 1 and Centre 2
        b1 = client.post(
            "/api/v1/bookings",
            json={
                "phone": "9876543211",
                "farmer_name": "Ramesh Centre One",
                "centre_id": 1,
                "slot_id": 1,
                "crop": "Wheat",
                "quantity_quintals": 30.0,
            },
        )
        assert b1.status_code == 200, b1.text
        token1 = b1.json()["token_number"]

        b2 = client.post(
            "/api/v1/bookings",
            json={
                "phone": "9876543212",
                "farmer_name": "Suresh Centre Two",
                "centre_id": 2,
                "slot_id": 2,
                "crop": "Gram",
                "quantity_quintals": 25.0,
            },
        )
        assert b2.status_code == 200, b2.text
        token2 = b2.json()["token_number"]

        # Staff of Centre 1 sees Centre 1 booking, blocked from Centre 2
        board1 = client.get(
            "/api/v1/staff/board/1",
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        assert board1.status_code == 200, board1.text
        assert any(item["token_number"] == token1 for item in board1.json()["queue"])

        denied_board2 = client.get(
            "/api/v1/staff/board/2",
            headers={"Authorization": f"Bearer {staff_token}"},
        )
        assert denied_board2.status_code == 403

        # Admin can view both Centre 1 and Centre 2
        admin_board2 = client.get(
            "/api/v1/staff/board/2",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert admin_board2.status_code == 200, admin_board2.text
        assert any(item["token_number"] == token2 for item in admin_board2.json()["queue"])


@pytest.mark.asyncio
async def test_websocket_queue_update_on_booking_and_sqlite_lifecycle(test_session_factory):
    with TestClient(app) as client:
        staff_token = _login(client, "staff_indore", "staff123")

        with client.websocket_connect("/ws/queue/1") as ws:
            res = client.post(
                "/api/v1/bookings",
                json={
                    "phone": "9876500001",
                    "farmer_name": "WS Farmer",
                    "centre_id": 1,
                    "slot_id": 1,
                    "crop": "Wheat",
                    "quantity_quintals": 20.0,
                },
            )
            assert res.status_code == 200, res.text
            booking_id = res.json()["id"]
            token_num = res.json()["token_number"]

            ws_msg = ws.receive_json()
            assert ws_msg["type"] == "QUEUE_UPDATED"
            assert ws_msg["centre_id"] == 1
            assert ws_msg["token_number"] == token_num

        # BOOKED -> ARRIVED -> PROCURED lifecycle on SQLite
        arrived = client.post(
            f"/api/v1/staff/update-status/{booking_id}",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={"to_status": "ARRIVED", "note": "Arrived at gate"},
        )
        assert arrived.status_code == 200, arrived.text
        assert arrived.json()["new_status"] == "ARRIVED"

        procured = client.post(
            f"/api/v1/staff/update-status/{booking_id}",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={"to_status": "PROCURED", "note": "Procured"},
        )
        assert procured.status_code == 200, procured.text
        assert procured.json()["new_status"] == "PROCURED"

        # Unauthorized cancellation rejected; matching token_or_code allowed
        # Completed bookings cannot be cancelled (Phase 2A state machine hardening).
        unauth_cancel = client.post(f"/api/v1/bookings/{booking_id}/cancel")
        assert unauth_cancel.status_code == 401

        auth_cancel = client.post(
            f"/api/v1/bookings/{booking_id}/cancel",
            params={"token_or_code": token_num},
        )
        assert auth_cancel.status_code == 409, auth_cancel.text
