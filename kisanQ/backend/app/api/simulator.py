from typing import List, Optional
from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.models import Centre, Slot, Booking, Message, BookingStatus, Farmer
from backend.app.schemas.schemas import InboundSMS, InboundIVR, CommsMessageResponse
from backend.app.services.slot_service import book_slot_atomic
from backend.app.services.status_tracker_service import cancel_booking_atomic
from backend.app.services.notify_engine import get_comms_provider
from backend.app.utils.security import mask_phone
from backend.app.api.auth import get_current_user
from backend.app.utils.security import hash_phone

router = APIRouter(prefix="/simulator", tags=["SMS & IVR Simulator"])

@router.post("/sms")
async def handle_inbound_sms(payload: InboundSMS, db: AsyncSession = Depends(get_db)):
    phone = "".join(filter(str.isdigit, payload.from_phone))[-10:] or "9876543210"
    text = payload.message.strip()
    comms = get_comms_provider()

    # Log incoming SMS
    in_msg = Message(
        phone=phone,
        channel="SMS",
        direction="INBOUND",
        content=text,
        status="RECEIVED",
        timestamp=datetime.now(timezone.utc)
    )
    db.add(in_msg)
    await db.commit()

    parts = text.split()
    cmd = parts[0].upper() if parts else ""

    if cmd == "BOOK":
        # Format: BOOK <CROP> <QTY> <CENTRE_CODE>
        # e.g., BOOK WHEAT 40 KQ-MP-IND-01
        if len(parts) < 4:
            reply = "किसानQ सहायता: स्लॉट बुक करने के लिए प्रारूप: BOOK <फसल> <मात्रा_क्विंटल> <केंद्र_कोड>\nउदा: BOOK WHEAT 40 KQ-MP-IND-01"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        crop = parts[1].capitalize()
        try:
            qty = float(parts[2])
        except ValueError:
            reply = "अमान्य मात्रा। कृपया क्विंटल में संख्या दर्ज करें। उदा: BOOK WHEAT 40 KQ-MP-IND-01"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        centre_code = parts[3].upper()
        centre_res = await db.execute(select(Centre).where(Centre.code == centre_code))
        centre = centre_res.scalar_one_or_none()
        if not centre:
            reply = f"केंद्र कोड {centre_code} अमान्य है। उपलब्ध केंद्र देखने के लिए SLOTS लिखकर भेजें।"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        # Find earliest slot with capacity
        slot_res = await db.execute(
            select(Slot).where(
                and_(Slot.centre_id == centre.id, Slot.date >= date.today(), Slot.booked_count < Slot.total_capacity)
            ).order_by(Slot.date.asc(), Slot.start_time.asc())
        )
        slot = slot_res.scalars().first()
        if not slot:
            reply = f"क्षमा करें, केंद्र {centre.name_hi} पर आज या कल के सभी स्लॉट पूर्ण हैं। कृपया बाद में प्रयास करें।"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        try:
            booking = await book_slot_atomic(
                db=db,
                slot_id=slot.id,
                farmer_name="SMS Farmer",
                phone=phone,
                crop=crop,
                quantity_quintals=qty,
                state=centre.state,
                district=centre.district,
                user_id="sms_channel"
            )
            # book_slot_atomic already dispatches confirmation SMS!
            return {"reply": f"स्लॉट बुक हो गया! टोकन: {booking.token_number}"}
        except Exception as e:
            reply = f"स्लॉट बुकिंग विफल: {str(e)}"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

    elif cmd == "SLOTS":
        # Format: SLOTS <CENTRE_CODE> or SLOTS
        centre_code = parts[1].upper() if len(parts) > 1 else None
        if centre_code:
            c_res = await db.execute(select(Centre).where(Centre.code == centre_code))
            centre = c_res.scalar_one_or_none()
            if not centre:
                reply = f"केंद्र कोड {centre_code} नहीं मिला।"
                await comms.send_sms(db, phone, reply)
                return {"reply": reply}
            
            slots_res = await db.execute(
                select(Slot).where(
                    and_(Slot.centre_id == centre.id, Slot.date >= date.today())
                ).order_by(Slot.date.asc(), Slot.start_time.asc()).limit(3)
            )
            slots = slots_res.scalars().all()
            lines = [f"{s.date.strftime('%d/%m')} {s.start_time.strftime('%H:%M')} (रिक्त: {s.total_capacity - s.booked_count})" for s in slots]
            reply = f"किसानQ स्लॉट ({centre.name_hi}):\n" + "\n".join(lines) + "\nबुक करने के लिए: BOOK <फसल> <क्विंटल> <कोड>"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}
        else:
            # List available centres
            c_res = await db.execute(select(Centre).where(Centre.is_active == True).limit(3))
            centres = c_res.scalars().all()
            lines = [f"{c.code}: {c.name_hi}" for c in centres]
            reply = "किसानQ प्रमुख केंद्र कोड:\n" + "\n".join(lines) + "\nस्लॉट जांचने के लिए: SLOTS <कोड>"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

    elif cmd == "STATUS":
        # Format: STATUS <TOKEN>
        if len(parts) < 2:
            reply = "कृपया टोकन नंबर दर्ज करें। प्रारूप: STATUS KQ-IND-26-XXXX"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        token = parts[1].upper()
        b_res = await db.execute(select(Booking).where(Booking.token_number == token))
        b = b_res.scalar_one_or_none()
        if not b:
            reply = f"टोकन {token} नहीं मिला। कृपया सही टोकन नंबर दर्ज करें।"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        farmer = await db.get(Farmer, b.farmer_id)
        if not farmer or farmer.phone_hash != hash_phone(phone):
            reply = "किसानQ: इस टोकन की जानकारी केवल पंजीकृत मोबाइल नंबर से प्राप्त की जा सकती है।"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}

        c = await db.get(Centre, b.centre_id)
        reply = (
            f"किसानQ स्थिति रिपोर्ट:\n"
            f"टोकन: {b.token_number}\n"
            f"स्थिति: {b.status.value}\n"
            f"फसल: {b.crop} ({b.quantity_quintals} Qtl)\n"
            f"केंद्र: {c.name_hi if c else ''}\n"
            f"अनुमानित प्रतीक्षा: {int(b.eta_minutes or 15)} मिनट"
        )
        await comms.send_sms(db, phone, reply)
        return {"reply": reply}

    elif cmd == "CANCEL":
        if len(parts) < 2:
            reply = "????? ???? ???? ???? ????? ???????: CANCEL KQ-IND-26-XXXX"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}
        token = parts[1].upper()
        b_res = await db.execute(select(Booking).where(Booking.token_number == token))
        b = b_res.scalar_one_or_none()
        if not b:
            reply = f"???? {token} ???? ?????"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}
        farmer = await db.get(Farmer, b.farmer_id)
        if not farmer or farmer.phone_hash != hash_phone(phone):
            reply = "?????Q: ?? ???? ?? ???? ??????? ?????? ???? ?? ?????? ???? ?? ???? ???"
            await comms.send_sms(db, phone, reply)
            return {"reply": reply}
        try:
            await cancel_booking_atomic(db, b.id, reason="SMS Cancel", updated_by="sms_channel", user_role="farmer")
            reply = f"?????Q: ???? ???? {token} ??????????? ?????? ?? ???? ??? ???"
        except HTTPException as e:
            reply = f"?????Q: {e.detail}"
        except Exception:
            reply = "?????Q: ?????????? ??? ?????? ???? ????? ???? ?????? ?????"
        await comms.send_sms(db, phone, reply)
        return {"reply": reply}

    else:
        reply = (
            "किसानQ 2-तरफा SMS सेवा:\n"
            "1. स्लॉट देखें: SLOTS <कोड>\n"
            "2. बुक करें: BOOK <फसल> <मात्रा> <कोड>\n"
            "3. स्थिति: STATUS <टोकन>\n"
            "4. निरस्त करें: CANCEL <टोकन>"
        )
        await comms.send_sms(db, phone, reply)
        return {"reply": reply}

@router.post("/ivr")
async def handle_inbound_ivr(payload: InboundIVR, db: AsyncSession = Depends(get_db)):
    phone = "".join(filter(str.isdigit, payload.from_phone))[-10:] or "9876543210"
    key = payload.key_pressed.strip()
    comms = get_comms_provider()

    if key == "1":
        prompt_text = "स्लॉट बुकिंग मेनू में आपका स्वागत है। निकटतम केंद्र पर उपलब्ध स्लॉट के लिए 1 दबाएं, या SMS द्वारा बुक करें।"
    elif key == "2":
        # Lookup latest booking
        from backend.app.utils.security import hash_phone
        p_hash = hash_phone(phone)
        from backend.app.models.models import Farmer
        f_res = await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))
        farmer = f_res.scalar_one_or_none()
        if farmer:
            b_res = await db.execute(
                select(Booking).where(Booking.farmer_id == farmer.id).order_by(desc(Booking.created_at))
            )
            latest = b_res.scalars().first()
            if latest:
                prompt_text = f"आपके टोकन नंबर {latest.token_number} की वर्तमान स्थिति {latest.status.value} है। अनुमानित समय {int(latest.eta_minutes or 20)} मिनट है।"
            else:
                prompt_text = "आपके मोबाइल नंबर पर कोई सक्रिय बुकिंग नहीं पाई गई।"
        else:
            prompt_text = "आपके मोबाइल नंबर से कोई सक्रिय पंजीकरण नहीं है।"
    elif key == "3":
        prompt_text = "किसानQ राष्ट्रीय किसान सहायता केंद्र हेल्पलाइन 1800-180-1551 से जोड़ा जा रहा है। कृपया प्रतीक्षा करें।"
    else:
        prompt_text = "किसानQ वॉयस सेवा में आपका स्वागत है। नया स्लॉट बुक करने के लिए 1 दबाएं। टोकन की स्थिति के लिए 2 दबाएं। किसान सहायता के लिए 3 दबाएं।"

    await comms.send_ivr(db, phone, prompt_text)
    return {
        "key_pressed": key,
        "voice_prompt_hindi": prompt_text
    }

@router.get("/messages", response_model=List[CommsMessageResponse])
async def get_simulator_messages(
    phone: Optional[str] = None,
    limit: int = 30,
    db: AsyncSession = Depends(get_db),
    user: Optional[dict] = Depends(get_current_user)
):
    role = user.get("role") if user else None
    if not user:
        if settings.COMMS_PROVIDER != "mock":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
        if not phone or len("".join(filter(str.isdigit, phone))[-10:]) != 10:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A valid 10-digit phone is required.")
    elif role == "farmer":
        user_phone = "".join(filter(str.isdigit, user.get("phone", "")))[-10:]
        requested = "".join(filter(str.isdigit, phone))[-10:] if phone else user_phone
        if requested != user_phone:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view another farmer's messages.")
        phone = user_phone

    query = select(Message)
    if phone:
        clean = "".join(filter(str.isdigit, phone))[-10:]
        query = query.where(Message.phone == clean)
    query = query.order_by(desc(Message.timestamp)).limit(limit)
    res = await db.execute(query)
    messages = res.scalars().all()
    return [
        CommsMessageResponse(
            id=m.id,
            phone=mask_phone(m.phone),
            channel=m.channel,
            direction=m.direction,
            content=m.content,
            status=m.status,
            timestamp=m.timestamp,
        )
        for m in reversed(messages)
    ]
