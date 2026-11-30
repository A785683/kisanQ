from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.models import Farmer, User, UserRole
from backend.app.schemas.schemas import (
    FarmerProfileResponse,
    FarmerProfileUpdate,
    FarmerRegisterRequest,
    OTPRequest,
    OTPVerify,
    StaffLogin,
    Token,
)
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.otp_service import request_otp as request_otp_service
from backend.app.services.otp_service import verify_otp as verify_otp_service
from backend.app.utils.security import (
    create_access_token,
    decode_access_token,
    encrypt_phone,
    hash_phone,
    mask_phone,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/staff-login", auto_error=False)


@router.post("/farmer/register", status_code=status.HTTP_201_CREATED)
async def register_farmer(data: FarmerRegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    p_hash = hash_phone(data.phone)
    existing = (await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Mobile number is already registered. Please log in instead.",
        )

    now = datetime.now(timezone.utc)
    farmer = Farmer(
        phone_encrypted=encrypt_phone(data.phone),
        phone_hash=p_hash,
        phone_masked=mask_phone(data.phone),
        name=data.name,
        state=data.state,
        district=data.district,
        tehsil=data.tehsil,
        village=data.village,
        pin_code=data.pin_code,
        language_pref=data.language_pref,
        profile_completed_at=now,
    )
    db.add(farmer)
    await db.commit()
    await db.refresh(farmer)

    payload, otp, cleaned_phone = await request_otp_service(db, phone=data.phone, request=request)
    comms = get_comms_provider()
    msg_text = f"किसानQ OTP: आपका पंजीकरण सत्यापन कोड {otp} है। यह {max(1, settings.OTP_TTL_SECONDS // 60)} मिनट के लिए मान्य है।"
    res = await comms.send_sms(db, cleaned_phone, msg_text)
    if not res.ok and (settings.COMMS_PROVIDER or "mock").lower() != "mock":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=res.error or "SMS gateway is currently unavailable. Please try again later.",
        )
    return payload


@router.post("/request-otp")
async def request_otp(data: OTPRequest, request: Request, db: AsyncSession = Depends(get_db)):
    if data.purpose == "login":
        p_hash = hash_phone(data.phone)
        existing = (await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))).scalar_one_or_none()
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No farmer account found for this mobile number. Please sign up first.",
            )

    payload, otp, cleaned_phone = await request_otp_service(db, phone=data.phone, request=request)
    comms = get_comms_provider()
    msg_text = f"किसानQ OTP: आपका सत्यापन कोड {otp} है। यह {max(1, settings.OTP_TTL_SECONDS // 60)} मिनट के लिए मान्य है। किसी के साथ साझा न करें।"
    res = await comms.send_sms(db, cleaned_phone, msg_text)
    if not res.ok and (settings.COMMS_PROVIDER or "mock").lower() != "mock":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=res.error or "SMS gateway is currently unavailable. Please try again later.",
        )
    return payload


@router.post("/logout")
async def logout():
    return {"success": True, "message": "Logged out successfully."}


@router.post("/verify-otp", response_model=Token)
async def verify_otp(data: OTPVerify, db: AsyncSession = Depends(get_db)):
    cleaned_phone = await verify_otp_service(db, phone=data.phone, otp=data.otp)
    p_hash = hash_phone(cleaned_phone)
    farmer = (await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))).scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if not farmer:
        if not data.name or not data.name.strip():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Farmer account not found. Please sign up first.",
            )
        farmer = Farmer(
            phone_encrypted=encrypt_phone(cleaned_phone),
            phone_hash=p_hash,
            phone_masked=mask_phone(cleaned_phone),
            name=data.name.strip(),
            state=data.state or "Madhya Pradesh",
            district=data.district or "Indore",
            tehsil=(data.tehsil or "").strip() or None,
            village=(data.village or "").strip() or None,
            pin_code=(data.pin_code or "").strip() or None,
            language_pref=(data.language_pref or "hi"),
            last_login_at=now,
            profile_completed_at=now,
        )
        db.add(farmer)
    else:
        if data.name and data.name.strip():
            farmer.name = data.name.strip()
        if data.state:
            farmer.state = data.state
        if data.district:
            farmer.district = data.district
        if data.tehsil is not None:
            farmer.tehsil = data.tehsil.strip() or None
        if data.village is not None:
            farmer.village = data.village.strip() or None
        if data.pin_code is not None:
            farmer.pin_code = str(data.pin_code).strip() or None
        if data.language_pref in {"hi", "en"}:
            farmer.language_pref = data.language_pref
        farmer.last_login_at = now
        if farmer.name and farmer.state and farmer.district and not farmer.profile_completed_at:
            farmer.profile_completed_at = now

    await db.commit()
    await db.refresh(farmer)

    token_payload = {
        "sub": f"farmer_{farmer.id}",
        "phone": cleaned_phone,
        "role": UserRole.FARMER.value,
        "farmer_id": farmer.id,
        "name": farmer.name,
    }
    access_token = create_access_token(token_payload)
    return Token(
        access_token=access_token,
        token_type="bearer",
        role=UserRole.FARMER.value,
        username=farmer.name,
        farmer_id=farmer.id,
    )

@router.post("/staff-login", response_model=Token)
async def staff_login(data: StaffLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password."
        )

    token_payload = {
        "sub": f"user_{user.id}",
        "username": user.username,
        "role": user.role.value,
        "centre_id": user.centre_id,
        "full_name": user.full_name
    }
    access_token = create_access_token(token_payload)

    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role.value,
        username=user.username,
        centre_id=user.centre_id
    )

async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> Optional[dict]:
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials.")
    return payload

def require_role(allowed_roles: list):
    async def role_checker(user: Optional[dict] = Depends(get_current_user)):
        if not user or user.get("role") not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient privileges.")
        return user
    return role_checker
