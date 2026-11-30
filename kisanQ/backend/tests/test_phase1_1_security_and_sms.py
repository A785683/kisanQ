from datetime import date, time
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from backend.app.main import app
from backend.app.config import Settings
from backend.app.database import Base, get_db
from backend.app.models.models import Centre, Slot, User, UserRole
from backend.app.utils.security import get_password_hash


@pytest_asyncio.fixture
async def isolated_db(tmp_path):
    db_file = tmp_path / "test_phase1_1.db"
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
        db.add(c1)
        await db.flush()

        s1 = Slot(
            centre_id=c1.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(12, 0),
            total_capacity=5,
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
        db.add_all([s1, staff_user, admin_user])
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

    from backend.app.config import settings as app_settings
    prev_expose = app_settings.EXPOSE_DEBUG_OTP
    app_settings.EXPOSE_DEBUG_OTP = True
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield factory
    finally:
        app_settings.EXPOSE_DEBUG_OTP = prev_expose
        app.dependency_overrides.clear()
        await test_engine.dispose()


def _login_staff(client: TestClient, username: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/staff-login",
        json={"username": username, "password": password},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _login_farmer(client: TestClient, phone: str) -> str:
    req_res = client.post("/api/v1/auth/request-otp", json={"phone": phone})
    assert req_res.status_code == 200, req_res.text
    otp = req_res.json().get("debug_otp")
    assert otp, "Expected debug_otp in development test mode"
    res = client.post(
        "/api/v1/auth/verify-otp",
        json={"phone": phone, "otp": otp, "name": "Test Farmer"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.mark.asyncio
async def test_sms_cancel_releases_slot_capacity_once_and_notifies(isolated_db):
    with TestClient(app) as client:
        book_res = client.post(
            "/api/v1/bookings",
            json={
                "phone": "9876543210",
                "farmer_name": "SMS Cancel Farmer",
                "centre_id": 1,
                "slot_id": 1,
                "crop": "Wheat",
                "quantity_quintals": 20.0,
            },
        )
        assert book_res.status_code == 200, book_res.text
        token = book_res.json()["token_number"]

        async with isolated_db() as db:
            slot = await db.get(Slot, 1)
            assert slot.booked_count == 1

        with client.websocket_connect("/ws/queue/1") as ws:
            cancel_res = client.post(
                "/api/v1/simulator/sms",
                json={"from_phone": "9876543210", "message": f"CANCEL {token}"},
            )
            assert cancel_res.status_code == 200, cancel_res.text
            ws_msg = ws.receive_json()
            assert ws_msg["type"] == "QUEUE_UPDATED"
            assert ws_msg["status"] == "CANCELLED"

        async with isolated_db() as db:
            slot = await db.get(Slot, 1)
            assert slot.booked_count == 0

        # Duplicate SMS CANCEL must not release capacity twice
        dup_res = client.post(
            "/api/v1/simulator/sms",
            json={"from_phone": "9876543210", "message": f"CANCEL {token}"},
        )
        assert dup_res.status_code == 200
        async with isolated_db() as db:
            slot = await db.get(Slot, 1)
            assert slot.booked_count == 0


@pytest.mark.asyncio
async def test_admin_analytics_authorization_and_public_stats(isolated_db):
    with TestClient(app) as client:
        pub = client.get("/api/v1/admin/public-stats")
        assert pub.status_code == 200, pub.text
        assert "total_centres" in pub.json()
        assert "centres_breakdown" not in pub.json()

        assert client.get("/api/v1/admin/kpis").status_code == 403
        assert client.get("/api/v1/admin/charts").status_code == 403

        staff_token = _login_staff(client, "staff_indore", "staff123")
        assert client.get(
            "/api/v1/admin/kpis",
            headers={"Authorization": f"Bearer {staff_token}"},
        ).status_code == 403

        admin_token = _login_staff(client, "admin", "admin123")
        assert client.get(
            "/api/v1/admin/kpis",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code == 200
        assert client.get(
            "/api/v1/admin/charts",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code == 200


@pytest.mark.asyncio
async def test_farmer_phone_privacy_on_bookings_and_simulator(isolated_db):
    with TestClient(app) as client:
        client.post(
            "/api/v1/bookings",
            json={
                "phone": "9876543211",
                "farmer_name": "Farmer One",
                "centre_id": 1,
                "slot_id": 1,
                "crop": "Wheat",
                "quantity_quintals": 15.0,
            },
        )

        # Unauthenticated /by-phone rejected
        assert client.get("/api/v1/bookings/by-phone", params={"phone": "9876543211"}).status_code == 403

        farmer1_token = _login_farmer(client, "9876543211")
        farmer2_token = _login_farmer(client, "9876543212")

        own = client.get(
            "/api/v1/bookings/by-phone",
            params={"phone": "9876543211"},
            headers={"Authorization": f"Bearer {farmer1_token}"},
        )
        assert own.status_code == 200, own.text
        assert len(own.json()) == 1
        assert own.json()[0]["phone_masked"] == "XXXXXX3211"

        # Farmer 2 cannot query Farmer 1's phone
        other = client.get(
            "/api/v1/bookings/by-phone",
            params={"phone": "9876543211"},
            headers={"Authorization": f"Bearer {farmer2_token}"},
        )
        assert other.status_code == 403

        # Simulator messages require phone when unauthenticated and mask phone in response
        assert client.get("/api/v1/simulator/messages").status_code == 400
        msgs = client.get("/api/v1/simulator/messages", params={"phone": "9876543211"})
        assert msgs.status_code == 200
        assert all(m["phone"] == "XXXXXX3211" for m in msgs.json())


def test_production_rejects_default_secrets():
    with pytest.raises(ValueError):
        Settings(ENVIRONMENT="production")

    prod_ok = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a-very-strong-production-secret-key-32chars",
        PHONE_ENCRYPTION_KEY="c3Ryb25nLXByb2R1Y3Rpb24tcGhvbmUta2V5LTM=",
        EXPOSE_DEBUG_OTP=False,
        DEMO_FIXED_OTP=False,
    )
    assert prod_ok.ENVIRONMENT == "production"
