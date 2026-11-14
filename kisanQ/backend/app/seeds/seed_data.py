import asyncio
import random
from datetime import date, time, datetime, timedelta, timezone
from sqlalchemy import select
from backend.app.database import engine, Base, AsyncSessionLocal
from backend.app.models.models import (
    Centre, Slot, Farmer, Booking, StatusEvent, User, UserRole, BookingStatus, Message, AuditLog
)
from backend.app.utils.security import encrypt_phone, hash_phone, mask_phone, get_password_hash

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

async def seed_database():
    print("Starting KisanQ database seeding...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Check if already seeded
        res = await db.execute(select(Centre))
        if res.scalars().first():
            print("Database already contains centres. Skipping duplicate seed.")
            return

        # 1. Insert Centres
        centres = []
        for c_data in CENTRES_DATA:
            centre = Centre(**c_data)
            db.add(centre)
            centres.append(centre)
        await db.commit()
        for c in centres:
            await db.refresh(c)
        print(f"Inserted {len(centres)} procurement centres.")

        # 2. Insert Users (Staff & Admin)
        admin_user = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            role=UserRole.ADMIN,
            full_name="National Procurement Director"
        )
        staff_indore = User(
            username="staff_indore",
            hashed_password=get_password_hash("staff123"),
            role=UserRole.STAFF,
            centre_id=centres[0].id,
            full_name="Shri Alok Sharma (Mandi Secretary, Indore)"
        )
        db.add_all([admin_user, staff_indore])
        await db.commit()
        print("Inserted staff and admin users.")

        # 3. Insert Slots for next 7 days for each centre
        today = date.today()
        all_slots = []
        for c in centres:
            for day_offset in range(8):  # today + 7 days
                d = today + timedelta(days=day_offset)
                for start_t, end_t in SLOT_WINDOWS:
                    slot = Slot(
                        centre_id=c.id,
                        date=d,
                        start_time=start_t,
                        end_time=end_t,
                        total_capacity=12,
                        booked_count=0,
                        version=1
                    )
                    db.add(slot)
                    all_slots.append(slot)
        await db.commit()
        for s in all_slots:
            await db.refresh(s)
        print(f"Inserted {len(all_slots)} time slots across centres.")

        # 4. Insert 200 Sample Farmers
        farmers = []
        for i in range(200):
            p_num = f"98{random.randint(10000000, 99999999)}"
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            c = random.choice(centres)
            farmer = Farmer(
                phone_encrypted=encrypt_phone(p_num),
                phone_hash=hash_phone(p_num),
                phone_masked=mask_phone(p_num),
                name=name,
                state=c.state,
                district=c.district,
                language_pref="hi"
            )
            db.add(farmer)
            farmers.append(farmer)
        await db.commit()
        for f in farmers:
            await db.refresh(f)
        print(f"Inserted {len(farmers)} realistic sample farmers.")

        # 5. Insert Sample Bookings in every status
        # Stages: BOOKED -> ARRIVED -> WEIGHED -> QUALITY_CHECK -> PROCURED -> PAYMENT
        statuses = [
            BookingStatus.BOOKED,
            BookingStatus.ARRIVED,
            BookingStatus.WEIGHED,
            BookingStatus.QUALITY_CHECK,
            BookingStatus.PROCURED,
            BookingStatus.PAYMENT
        ]
        
        # Distribute 120 bookings across today's slots for Indore and other centres
        today_indore_slots = [s for s in all_slots if s.centre_id == centres[0].id and s.date == today]
        booking_count = 0

        for i, farmer in enumerate(farmers[:80]):
            slot = today_indore_slots[i % len(today_indore_slots)] if today_indore_slots else all_slots[0]
            if slot.booked_count < slot.total_capacity:
                slot.booked_count += 1
                status = statuses[i % len(statuses)]
                crop = random.choice(["Wheat", "Soybean", "Gram", "Mustard"])
                qty = round(random.uniform(20.0, 95.0), 1)
                
                parts = centres[0].code.split("-")
                short = parts[2] if len(parts) >= 3 else "IND"
                token_num = f"KQ-{short}-26-{1000 + i}"
                booking_code = f"BK{random.randint(10000, 99999)}"

                b = Booking(
                    token_number=token_num,
                    booking_code=booking_code,
                    farmer_id=farmer.id,
                    slot_id=slot.id,
                    centre_id=slot.centre_id,
                    crop=crop,
                    quantity_quintals=qty,
                    status=status,
                    eta_minutes=max(5.0, 15.0 * (i % 6)),
                    eta_alert_sent=(status != BookingStatus.BOOKED),
                    created_at=datetime.now(timezone.utc) - timedelta(hours=random.randint(1, 12)),
                    updated_at=datetime.now(timezone.utc)
                )
                db.add(b)
                await db.flush()

                # Status event
                ev = StatusEvent(
                    booking_id=b.id,
                    from_status=BookingStatus.BOOKED.value if status != BookingStatus.BOOKED else None,
                    to_status=status.value,
                    note=f"Sample initial seed state: {status.value}",
                    is_manual=False,
                    updated_by="seed_data",
                    timestamp=b.created_at
                )
                db.add(ev)
                booking_count += 1

        await db.commit()
        print(f"Inserted {booking_count} sample bookings across all lifecycle stages.")
        print("Database seeding completed successfully.")

if __name__ == "__main__":
    asyncio.run(seed_database())
