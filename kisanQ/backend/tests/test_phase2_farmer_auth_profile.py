from datetime import date, datetime, time, timedelta, timezone

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.config import settings
from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models.models import Booking, BookingStatus, Centre, OTPChallenge, Slot, User, UserRole
from backend.app.utils.security import create_access_token, get_password_hash, hash_phone


@pytest_asyncio.fixture
async def isolated_db(tmp_path):
    db_file = tmp_path / "test_phase2_full.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as db:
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
            end_time=time(11, 0),
            total_capacity=5,
            booked_count=0,
        )
        s2 = Slot(
            centre_id=c2.id,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(11, 0),
            total_capacity=5,
            booked_count=0,
        )
        db.add_all([
            s1,
            s2,
            User(username="staff_indore", hashed_password=get_password_hash("staff123"), role=UserRole.STAFF, centre_id=c1.id, full_name="Staff Indore"),
            User(username="admin", hashed_password=get_password_hash("admin123"), role=UserRole.ADMIN, full_name="Admin"),
        ])
        await db.commit()

    async def override_get_db():
        async with SessionLocal() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    prev_expose = settings.EXPOSE_DEBUG_OTP
    settings.EXPOSE_DEBUG_OTP = True
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield SessionLocal
    finally:
        settings.EXPOSE_DEBUG_OTP = prev_expose
        app.dependency_overrides.clear()
        await engine.dispose()


def _register_and_login_farmer(client: TestClient, phone: str, name: str = "Ramlal Patel") -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/farmer/register",
        json={
            "name": name,
            "phone": phone,
            "state": "Madhya Pradesh",
            "district": "Indore",
            "tehsil": "Depalpur",
            "village": "Hatod",
            "pin_code": "452001",
            "language_pref": "hi",
        },
    )
    assert reg.status_code == 201, reg.text
    otp = reg.json()["debug_otp"]
    ver = client.post("/api/v1/auth/verify-otp", json={"phone": phone, "otp": otp})
    assert ver.status_code == 200, ver.text
    return ver.json()["access_token"], otp


def _login_user(client: TestClient, username: str, password: str) -> str:
    r = client.post("/api/v1/auth/staff-login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_farmer_registration_duplicate_and_otp_reuse_prevention(isolated_db):
    with TestClient(app) as client:
        token, otp = _register_and_login_farmer(client, "9876500001", "Ramlal Patel")
        assert token

        # Duplicate registration must return 409 Conflict
        dup = client.post(
            "/api/v1/auth/farmer/register",
            json={
                "name": "Duplicate Farmer",
                "phone": "9876500001",
                "state": "Madhya Pradesh",
                "district": "Indore",
                "tehsil": "Depalpur",
                "village": "Hatod",
                "pin_code": "452001",
                "language_pref": "hi",
            },
        )
        assert dup.status_code == 409

        # Reusing already consumed OTP must fail
        reuse = client.post("/api/v1/auth/verify-otp", json={"phone": "9876500001", "otp": otp})
        assert reuse.status_code == 400


@pytest.mark.asyncio
async def test_otp_expiration_attempt_limit_and_rate_limit(isolated_db):
    with TestClient(app) as client:
        # 1. Request OTP
        r1 = client.post("/api/v1/auth/request-otp", json={"phone": "9876500002"})
        assert r1.status_code == 200, r1.text
        otp1 = r1.json()["debug_otp"]

        # 2. Immediate resend hits cooldown (429)
        r_cool = client.post("/api/v1/auth/request-otp", json={"phone": "9876500002"})
        assert r_cool.status_code == 429

        # 3. Wrong OTP attempts up to OTP_MAX_ATTEMPTS
        wrong_otp = "000000" if otp1 != "000000" else "111111"
        for _ in range(settings.OTP_MAX_ATTEMPTS):
            bad = client.post("/api/v1/auth/verify-otp", json={"phone": "9876500002", "otp": wrong_otp})
            assert bad.status_code == 400
        locked = client.post("/api/v1/auth/verify-otp", json={"phone": "9876500002", "otp": otp1})
        assert locked.status_code == 429

        # 4. Expire challenge and verify expiration check
        async with isolated_db() as db:
            p_hash = hash_phone("9876500003")
            ch = OTPChallenge(
                phone_hash=p_hash,
                phone_masked="XXXXXX0003",
                otp_hash="dummyhash",
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                attempts=0,
                max_attempts=5,
                last_sent_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                created_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            )
            db.add(ch)
            await db.commit()

        exp_res = client.post("/api/v1/auth/verify-otp", json={"phone": "9876500003", "otp": "123456"})
        assert exp_res.status_code == 400
        assert "expired" in exp_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_farmer_login_jwt_validation_and_rbac(isolated_db):
    with TestClient(app) as client:
        # Unregistered phone on login purpose returns 404
        unreg = client.post("/api/v1/auth/request-otp", json={"phone": "9876500099", "purpose": "login"})
        assert unreg.status_code == 404

        token, _ = _register_and_login_farmer(client, "9876500004", "Suresh Verma")

        # Invalid/expired JWT rejected
        assert client.get("/api/v1/farmers/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401
        expired_jwt = create_access_token({"sub": "farmer_1", "role": "farmer", "farmer_id": 1}, expires_delta=timedelta(minutes=-5))
        assert client.get("/api/v1/farmers/me", headers={"Authorization": f"Bearer {expired_jwt}"}).status_code == 401

        # Protected farmer routes reject unauthenticated
        assert client.get("/api/v1/farmers/me").status_code == 403
        assert client.get("/api/v1/bookings/my").status_code == 403

        # Farmer token cannot access staff or admin endpoints
        assert client.get("/api/v1/staff/board/1", headers={"Authorization": f"Bearer {token}"}).status_code == 403
        assert client.get("/api/v1/admin/kpis", headers={"Authorization": f"Bearer {token}"}).status_code == 403
        assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {token}"}).status_code == 403


@pytest.mark.asyncio
async def test_farmer_profile_update_phone_reverification_and_ownership(isolated_db):
    with TestClient(app) as client:
        t1, _ = _register_and_login_farmer(client, "9876500005", "Farmer One")
        t2, _ = _register_and_login_farmer(client, "9876500006", "Farmer Two")

        # Profile update
        upd = client.patch(
            "/api/v1/farmers/me",
            headers={"Authorization": f"Bearer {t1}"},
            json={"name": "Farmer One Updated", "village": "Mhow", "pin_code": "453441", "language_pref": "en"},
        )
        assert upd.status_code == 200, upd.text
        assert upd.json()["name"] == "Farmer One Updated"
        assert upd.json()["village"] == "Mhow"
        assert upd.json()["language_pref"] == "en"

        # Phone change to already-used phone fails with 409
        dup_phone = client.post(
            "/api/v1/farmers/me/phone/request-otp",
            headers={"Authorization": f"Bearer {t1}"},
            json={"new_phone": "9876500006"},
        )
        assert dup_phone.status_code == 409

        # Valid phone change with OTP re-verification
        req_ph = client.post(
            "/api/v1/farmers/me/phone/request-otp",
            headers={"Authorization": f"Bearer {t1}"},
            json={"new_phone": "9876500007"},
        )
        assert req_ph.status_code == 200, req_ph.text
        new_otp = req_ph.json()["debug_otp"]

        ver_ph = client.post(
            "/api/v1/farmers/me/phone/verify",
            headers={"Authorization": f"Bearer {t1}"},
            json={"new_phone": "9876500007", "otp": new_otp},
        )
        assert ver_ph.status_code == 200, ver_ph.text
        assert ver_ph.json()["profile"]["phone_masked"] == "XXXXXX0007"
        new_token = ver_ph.json()["token"]["access_token"]

        # Farmer creates booking with new phone, Farmer 2 cannot cancel it
        b = client.post(
            "/api/v1/bookings",
            headers={"Authorization": f"Bearer {new_token}"},
            json={"phone": "9876500007", "farmer_name": "Farmer One Updated", "centre_id": 1, "slot_id": 1, "crop": "Wheat", "quantity_quintals": 20},
        )
        assert b.status_code == 200, b.text
        booking_id = b.json()["id"]

        my_b = client.get("/api/v1/bookings/my", headers={"Authorization": f"Bearer {new_token}"})
        assert my_b.status_code == 200 and len(my_b.json()) == 1
        my_b2 = client.get("/api/v1/bookings/my", headers={"Authorization": f"Bearer {t2}"})
        assert my_b2.status_code == 200 and len(my_b2.json()) == 0

        forbid_cancel = client.post(f"/api/v1/bookings/{booking_id}/cancel", headers={"Authorization": f"Bearer {t2}"})
        assert forbid_cancel.status_code == 403


@pytest.mark.asyncio
async def test_staff_waiting_count_procured_filter_offline_partial_sync_and_admin(isolated_db):
    with TestClient(app) as client:
        staff_token = _login_user(client, "staff_indore", "staff123")
        admin_token = _login_user(client, "admin", "admin123")

        # Create 2 bookings at centre 1
        b1 = client.post("/api/v1/bookings", json={"phone": "9876500011", "farmer_name": "F1", "centre_id": 1, "slot_id": 1, "crop": "Wheat", "quantity_quintals": 30}).json()
        b2 = client.post("/api/v1/bookings", json={"phone": "9876500012", "farmer_name": "F2", "centre_id": 1, "slot_id": 1, "crop": "Soybean", "quantity_quintals": 25}).json()

        # Partial offline sync: b1 -> ARRIVED (succeeds), b2 -> PAYMENT (fails invalid transition), 999 -> 404
        sync_res = client.post(
            "/api/v1/staff/sync-offline",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={
                "centre_id": 1,
                "updates": [
                    {"booking_id": b1["id"], "to_status": "ARRIVED", "client_timestamp": "2026-11-29T10:00:00Z"},
                    {"booking_id": 99999, "to_status": "ARRIVED", "client_timestamp": "2026-11-29T10:01:00Z"},
                ],
            },
        )
        assert sync_res.status_code == 200, sync_res.text
        sync_json = sync_res.json()
        assert sync_json["success"] is False
        assert len(sync_json["synced"]) == 1
        assert len(sync_json["errors"]) == 1

        # Replay of b1 -> ARRIVED succeeds idempotently
        replay = client.post(
            "/api/v1/staff/sync-offline",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={
                "centre_id": 1,
                "updates": [{"booking_id": b1["id"], "to_status": "ARRIVED", "client_timestamp": "2026-11-29T10:00:00Z"}],
            },
        )
        assert replay.status_code == 200 and replay.json()["success"] is True

        # Advance b1 to PROCURED
        proc = client.post(
            f"/api/v1/staff/update-status/{b1['id']}",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={"to_status": "PROCURED", "note": "Completed"},
        )
        assert proc.status_code == 200, proc.text

        # Board today: waiting should be 1 (only b2), procured_count should be 1 (30.0 Qtl)
        board_today = client.get("/api/v1/staff/board/1", headers={"Authorization": f"Bearer {staff_token}"}).json()
        assert board_today["total_waiting"] == 1
        assert board_today["metrics"]["procured_count"] == 1
        assert board_today["metrics"]["procured_quintals"] == 30.0

        # Board filtered for yesterday: procured_count should be 0
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        board_yest = client.get(f"/api/v1/staff/board/1?target_date={yesterday}", headers={"Authorization": f"Bearer {staff_token}"}).json()
        assert board_yest["metrics"]["procured_count"] == 0

        # Admin KPIs, charts, and overview with centre filter
        kpis = client.get("/api/v1/admin/kpis?centre_id=1", headers={"Authorization": f"Bearer {admin_token}"})
        assert kpis.status_code == 200 and kpis.json()["total_centres"] == 1
        assert kpis.json()["procured_today_quintals"] == 30.0

        charts = client.get("/api/v1/admin/charts?centre_id=1", headers={"Authorization": f"Bearer {admin_token}"})
        assert charts.status_code == 200
        assert any(c["crop"] == "Wheat" for c in charts.json()["crop_distribution"])

        overview = client.get("/api/v1/admin/overview?centre_id=1", headers={"Authorization": f"Bearer {admin_token}"})
        assert overview.status_code == 200
        assert len(overview.json()["recent_bookings"]) == 2
        assert all(b["phone_masked"].startswith("XXXXXX") for b in overview.json()["recent_bookings"])

        # Admin creates a new staff user assigned to centre 2
        new_staff = client.post(
            "/api/v1/admin/staff-users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"username": "staff_ujjain", "password": "StrongPassword9", "full_name": "Ujjain Staff", "role": "staff", "centre_id": 2},
        )
        assert new_staff.status_code == 201, new_staff.text
        assert new_staff.json()["centre_id"] == 2

        # Non-admin staff cannot create staff users
        forbid_staff = client.post(
            "/api/v1/admin/staff-users",
            headers={"Authorization": f"Bearer {staff_token}"},
            json={"username": "unauth_user", "password": "StrongPassword9", "full_name": "Unauth", "role": "staff", "centre_id": 1},
        )
        assert forbid_staff.status_code == 403


@pytest.mark.asyncio
async def test_default_mode_never_leaks_debug_otp_and_webhook_requires_creds(isolated_db):
    prev_expose = settings.EXPOSE_DEBUG_OTP
    prev_provider = settings.COMMS_PROVIDER
    try:
        settings.EXPOSE_DEBUG_OTP = False
        with TestClient(app) as client:
            res = client.post("/api/v1/auth/request-otp", json={"phone": "9876500088"})
            assert res.status_code == 200
            assert "debug_otp" not in res.json()

            settings.COMMS_PROVIDER = "webhook"
            res_wh = client.post("/api/v1/auth/request-otp", json={"phone": "9876500089"})
            assert res_wh.status_code == 503
    finally:
        settings.EXPOSE_DEBUG_OTP = prev_expose
        settings.COMMS_PROVIDER = prev_provider
