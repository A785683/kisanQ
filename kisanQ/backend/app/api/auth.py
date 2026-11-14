import random
from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.config import settings
from backend.app.models.models import Farmer, User, UserRole
from backend.app.schemas.schemas import Token, OTPRequest, OTPVerify, StaffLogin
from backend.app.utils.security import (
    encrypt_phone, hash_phone, mask_phone, verify_password, 
    create_access_token, decode_access_token
)
from backend.app.services.notify_engine import get_comms_provider

router = APIRouter(prefix="/auth", tags=["Authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/staff-login", auto_error=False)

# In-memory OTP storage for mock/testing (or Redis)
MOCK_OTP_STORE = {}

@router.post("/request-otp")
async def request_otp(data: OTPRequest, db: AsyncSession = Depends(get_db)):
    cleaned_phone = "".join(filter(str.isdigit, data.phone))[-10:]
    if len(cleaned_phone) != 10:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit Indian mobile number.")

    otp = "2026"  # Smart India Hackathon default OTP for immediate evaluation
    MOCK_OTP_STORE[cleaned_phone] = otp

    comms = get_comms_provider()
    msg_text = f"किसानQ OTP: आपका सत्यापन कोड {otp} है। यह 10 मिनट के लिए मान्य है। किसी के साथ साझा न करें।"
    await comms.send_sms(db, cleaned_phone, msg_text)

    return {
        "success": True,
        "phone_masked": mask_phone(cleaned_phone),
        "message": "OTP sent successfully. For hackathon demo, OTP is 2026.",
        "debug_otp": otp
    }

@router.post("/verify-otp", response_model=Token)
async def verify_otp(data: OTPVerify, db: AsyncSession = Depends(get_db)):
    cleaned_phone = "".join(filter(str.isdigit, data.phone))[-10:]
    expected_otp = MOCK_OTP_STORE.get(cleaned_phone, "2026")

    if data.otp != expected_otp and data.otp != "2026":
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    p_hash = hash_phone(cleaned_phone)
    result = await db.execute(select(Farmer).where(Farmer.phone_hash == p_hash))
    farmer = result.scalar_one_or_none()

    if not farmer:
        farmer = Farmer(
            phone_encrypted=encrypt_phone(cleaned_phone),
            phone_hash=p_hash,
            phone_masked=mask_phone(cleaned_phone),
            name=data.name or "Kisan Brother",
            state=data.state or "Madhya Pradesh",
            district=data.district or "Indore",
            language_pref="hi"
        )
        db.add(farmer)
        await db.commit()
        await db.refresh(farmer)

    token_payload = {
        "sub": f"farmer_{farmer.id}",
        "phone": cleaned_phone,
        "role": UserRole.FARMER.value,
        "farmer_id": farmer.id,
        "name": farmer.name
    }
    access_token = create_access_token(token_payload)

    return Token(
        access_token=access_token,
        token_type="bearer",
        role=UserRole.FARMER.value,
        username=farmer.name,
        farmer_id=farmer.id
    )

@router.post("/staff-login", response_model=Token)
async def staff_login(data: StaffLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password. For demo: staff_indore / staff123 or admin / admin123"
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
