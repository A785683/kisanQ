import asyncio
import random
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select

from backend.app.config import settings
from backend.app.database import AsyncSessionLocal, Base, engine
from backend.app.models.models import (
    AuditLog,
    Booking,
    BookingStatus,
    Centre,
    Farmer,
    Message,
    Slot,
    StatusEvent,
    User,
    UserRole,
)
from backend.app.services.slot_generation_service import ensure_rolling_slots
from backend.app.utils.security import encrypt_phone, get_password_hash, hash_phone, mask_phone

CENTRES_DATA = [
    {
        "code": "KQ-MP-IND-01",
        "name_en": "Indore Central Grain Procurement Mandi",
        "name_hi": "इंदौर केंद्रीय कृषि उपज उपार्जन मंडी",
        "state": "Madhya Pradesh",
        "district": "Indore",
        "address": "Sanwer Road, Sector B, Indore, MP 452015",
        "operating_hours": "08:00 AM - 05:30 PM",
        "crops_accepted": "Wheat,Soybean,Gram,Mustard"
    },
    {
        "code": "KQ-MP-UJJ-02",
        "name_en": "Ujjain Mahakal Krishi Upaj Mandi",
        "name_hi": "उज्जैन महाकाल कृषि उपज मंडी",
        "state": "Madhya Pradesh",
        "district": "Ujjain",
        "address": "Agar Road, Ujjain, MP 456006",
        "operating_hours": "08:30 AM - 05:00 PM",
        "crops_accepted": "Wheat,Soybean,Gram"
    },
    {
        "code": "KQ-MP-BHP-03",
        "name_en": "Bhopal Karond Procurement Yard",
        "name_hi": "भोपाल करोंद उपार्जन प्रांगण",
        "state": "Madhya Pradesh",
        "district": "Bhopal",
        "address": "Karond Bypass, Bhopal, MP 462038",
        "operating_hours": "08:00 AM - 05:00 PM",
        "crops_accepted": "Wheat,Soybean,Paddy,Gram"
    },
    {
        "code": "KQ-PB-LDH-04",
        "name_en": "Ludhiana New Grain Market (Khanna Yard)",
        "name_hi": "लुधियाना नई अनाज मंडी (खन्ना यार्ड)",
        "state": "Punjab",
        "district": "Ludhiana",
        "address": "GT Road, Khanna, Ludhiana, Punjab 141401",
        "operating_hours": "07:30 AM - 06:00 PM",
        "crops_accepted": "Wheat,Paddy,Mustard"
    },
    {
        "code": "KQ-PB-PTL-05",
        "name_en": "Patiala Sirhind Road Mandi",
        "name_hi": "पटियाला सरहिंद रोड मंडी",
        "state": "Punjab",
        "district": "Patiala",
        "address": "Near Focal Point, Patiala, Punjab 147001",
        "operating_hours": "08:00 AM - 05:30 PM",
        "crops_accepted": "Wheat,Paddy"
    },
    {
        "code": "KQ-HR-KRN-06",
        "name_en": "Karnal Rice & Grain Procurement Complex",
        "name_hi": "करनाल चावल एवं अनाज उपार्जन परिसर",
        "state": "Haryana",
        "district": "Karnal",
        "address": "Sector 37, Near GT Road, Karnal, Haryana 132001",
        "operating_hours": "08:00 AM - 05:30 PM",
        "crops_accepted": "Wheat,Paddy,Mustard"
    },
    {
        "code": "KQ-HR-AMB-07",
        "name_en": "Ambala City Anaj Mandi",
        "name_hi": "अंबाला सिटी अनाज मंडी",
        "state": "Haryana",
        "district": "Ambala",
        "address": "Old Grain Market, Ambala, Haryana 134003",
        "operating_hours": "08:30 AM - 05:00 PM",
        "crops_accepted": "Wheat,Mustard,Paddy"
    },
    {
        "code": "KQ-UP-AGR-08",
        "name_en": "Agra Sikandra Krishi Utpadan Mandi",
        "name_hi": "आगरा सिकंदरा कृषि उत्पादन मंडी",
        "state": "Uttar Pradesh",
        "district": "Agra",
        "address": "NH-19, Sikandra, Agra, UP 282007",
        "operating_hours": "08:00 AM - 05:00 PM",
        "crops_accepted": "Wheat,Mustard,Paddy,Gram"
    },
    {
        "code": "KQ-UP-LKO-09",
        "name_en": "Lucknow Sitapur Road Naveen Mandi",
        "name_hi": "लखनऊ सीतापुर रोड नवीन मंडी स्थल",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "address": "Sitapur Road, Aliganj, Lucknow, UP 226021",
        "operating_hours": "08:00 AM - 05:30 PM",
        "crops_accepted": "Wheat,Paddy,Gram,Tur"
    },
    {
        "code": "KQ-RJ-KOT-10",
        "name_en": "Kota Bhamashah Mandi Complex",
        "name_hi": "कोटा भामाशाह मंडी परिसर",
        "state": "Rajasthan",
        "district": "Kota",
        "address": "Anantpura, Kota, Rajasthan 324005",
        "operating_hours": "08:30 AM - 05:30 PM",
        "crops_accepted": "Wheat,Soybean,Mustard,Gram"
    },
    {
        "code": "KQ-RJ-JPR-11",
        "name_en": "Jaipur Surajpole Krishi Mandi",
        "name_hi": "जयपुर सूरजपोल कृषि मंडी",
        "state": "Rajasthan",
        "district": "Jaipur",
        "address": "Surajpole Gate, Jaipur, Rajasthan 302003",
        "operating_hours": "08:00 AM - 05:00 PM",
        "crops_accepted": "Wheat,Mustard,Gram"
    },
    {
        "code": "KQ-MH-NGP-12",
        "name_en": "Nagpur Kalamna Grain & Oilseed Market",
        "name_hi": "नागपुर कलमना अनाज एवं तिलहन बाजार",
        "state": "Maharashtra",
        "district": "Nagpur",
        "address": "Kalamna Market Yard, Nagpur, Maharashtra 440026",
        "operating_hours": "08:30 AM - 05:30 PM",
        "crops_accepted": "Soybean,Tur,Wheat,Gram"
    },
    {
        "code": "KQ-MH-NSK-13",
        "name_en": "Nashik Dindori Road APMC Sub-Yard",
        "name_hi": "नासिक दिंडोरी रोड कृषि उपज उप-बाजार",
        "state": "Maharashtra",
        "district": "Nashik",
        "address": "Dindori Naka, Nashik, Maharashtra 422004",
        "operating_hours": "08:00 AM - 05:00 PM",
        "crops_accepted": "Soybean,Wheat,Gram"
    },
    {
        "code": "KQ-GJ-RJK-14",
        "name_en": "Rajkot Bedi Yard APMC Mandi",
        "name_hi": "राजकोट बेडी यार्ड एपीएमसी मंडी",
        "state": "Gujarat",
        "district": "Rajkot",
        "address": "Morbi Road, Bedi, Rajkot, Gujarat 360003",
        "operating_hours": "08:00 AM - 05:00 PM",
        "crops_accepted": "Wheat,Gram,Mustard"
    }
]

SLOT_WINDOWS = [
    (time(8, 0), time(10, 0)),
    (time(10, 0), time(12, 0)),
    (time(12, 0), time(14, 0)),
    (time(14, 0), time(16, 0)),
    (time(16, 0), time(18, 0))
]

FIRST_NAMES = [
    "Ramesh", "Suresh", "Ramratan", "Dinesh", "Mukesh", "Rajesh", "Kailash", "Jagdish",
    "Gopal", "Kamlesh", "Mahesh", "Devendra", "Pawan", "Bhagwan", "Santosh", "Vinod",
    "Hariram", "Bhanwar", "Shivcharan", "Radheshyam", "Madanlal", "Kishan", "Omkar"
]
LAST_NAMES = [
    "Patidar", "Yadav", "Sharma", "Verma", "Choudhary", "Singh", "Dhaker", "Gurjar",
    "Lodhi", "Pawar", "Patel", "Thakur", "Mishra", "Jat", "Ahirwar", "Meena"
]
CROPS = ["Wheat", "Soybean", "Gram", "Mustard", "Paddy", "Tur"]

async def seed_database(*, seed_demo_bookings: bool = False):
    """Idempotent seed: safe for existing DB. Adds missing centres/users and rolling slots only."""
    print("--- Seeding KisanQ database (idempotent) ---")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Centres: insert missing by code
        existing_codes = set((await db.execute(select(Centre.code))).scalars().all())
        created_centres = []
        for c in CENTRES_DATA:
            if c["code"] in existing_codes:
                continue
            centre = Centre(**c)
            db.add(centre)
            created_centres.append(centre)
        if created_centres:
            await db.commit()
        centres = (await db.execute(select(Centre).order_by(Centre.id.asc()))).scalars().all()
        print(f"Centres ready: {len(centres)} (added {len(created_centres)})")

        # Rolling slots for active centres
        slot_result = await ensure_rolling_slots(db, days=settings.SLOT_GENERATION_DAYS)
        print(f"Rolling slots ensured: {slot_result}")

        # Users: create only missing (never use hardcoded defaults in production)
        is_prod = (settings.ENVIRONMENT or "development").lower() == "production"
        admin_pwd = (settings.SEED_ADMIN_PASSWORD or "").strip() or (None if is_prod else "admin123")
        staff_pwd = (settings.SEED_STAFF_PASSWORD or "").strip() or (None if is_prod else "staff123")

        existing_usernames = set((await db.execute(select(User.username))).scalars().all())
        if "admin" not in existing_usernames:
            if admin_pwd:
                db.add(User(username="admin", hashed_password=get_password_hash(admin_pwd), role=UserRole.ADMIN, centre_id=None, full_name="National Procurement Director"))
            else:
                print("Skipping 'admin' user seed in production: SEED_ADMIN_PASSWORD not set.")

        code_to_centre = {c.code: c for c in centres}
        staff_accounts = [
            ("staff_indore", "KQ-MP-IND-01", "Shri Alok Sharma (Mandi Secretary, Indore)"),
            ("staff_ujjain", "KQ-MP-UJJ-02", "Mandi Staff Ujjain"),
            ("staff_bhopal", "KQ-MP-BHP-03", "Mandi Staff Bhopal"),
        ]
        if staff_pwd:
            for uname, code, fullname in staff_accounts:
                if uname in existing_usernames:
                    continue
                centre = code_to_centre.get(code)
                db.add(User(username=uname, hashed_password=get_password_hash(staff_pwd), role=UserRole.STAFF, centre_id=centre.id if centre else None, full_name=fullname))
        else:
            print("Skipping staff user seed in production: SEED_STAFF_PASSWORD not set.")
        await db.commit()
        print("Staff/admin user check complete.")

        if seed_demo_bookings:
            existing = (await db.execute(select(Booking.id).limit(1))).scalar_one_or_none()
            if existing:
                print("Demo bookings requested but bookings already exist; skipping.")
            else:
                print("Creating small demo booking set (explicitly requested)...")
                # minimal safe demo data only when DB has no bookings
                farmers = []
                for i in range(10):
                    phone = f"989000{i:04d}"
                    farmers.append(Farmer(phone_encrypted=encrypt_phone(phone), phone_hash=hash_phone(phone), phone_masked=mask_phone(phone), name=f"Demo Farmer {i+1}", state="Madhya Pradesh", district="Indore", language_pref="hi"))
                db.add_all(farmers)
                await db.commit()
                for f in farmers:
                    await db.refresh(f)
                slots = (await db.execute(select(Slot).order_by(Slot.date.asc(), Slot.start_time.asc()).limit(20))).scalars().all()
                for i, s in enumerate(slots[:10]):
                    if s.booked_count >= s.total_capacity:
                        continue
                    b = Booking(token_number=f"KQ-DEMO-26-{3000+i}", booking_code=f"BKD{i:04d}", farmer_id=farmers[i].id, slot_id=s.id, centre_id=s.centre_id, crop="Wheat", quantity_quintals=20.0+i, status=BookingStatus.BOOKED, eta_minutes=15.0, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
                    s.booked_count += 1
                    db.add(b)
                    await db.flush()
                    db.add(StatusEvent(booking_id=b.id, from_status=None, to_status=BookingStatus.BOOKED.value, note="Demo seed", is_manual=False, updated_by="seed_script", timestamp=datetime.now(timezone.utc)))
                await db.commit()
                print("Demo bookings created.")
        print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed_database())
