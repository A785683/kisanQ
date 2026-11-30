from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.auth import require_role
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.models import Farmer, UserRole
from backend.app.schemas.schemas import (
    FarmerProfileResponse,
    FarmerProfileUpdate,
    PhoneChangeRequest,
    PhoneChangeVerify,
    Token,
)
from backend.app.services.audit_service import log_audit
from backend.app.services.notify_engine import get_comms_provider
from backend.app.services.otp_service import request_otp as request_otp_service
from backend.app.services.otp_service import verify_otp as verify_otp_service
from backend.app.utils.security import create_access_token, encrypt_phone, hash_phone, mask_phone

router = APIRouter(prefix="/farmers", tags=["Farmers"])


def _to_profile(farmer: Farmer) -> FarmerProfileResponse:
    return FarmerProfileResponse(
        id=farmer.id,
        name=farmer.name,
        phone_masked=farmer.phone_masked,
        state=farmer.state,
        district=farmer.district,
        tehsil=farmer.tehsil,
        village=farmer.village,
        pin_code=farmer.pin_code,
        language_pref=farmer.language_pref,
        last_login_at=farmer.last_login_at,
        profile_completed_at=farmer.profile_completed_at,
    )


@router.get("/me", response_model=FarmerProfileResponse)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer"])),
):
    farmer = await db.get(Farmer, int(user.get("farmer_id")))
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")
    return _to_profile(farmer)


@router.patch("/me", response_model=FarmerProfileResponse)
async def update_my_profile(
    payload: FarmerProfileUpdate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer"])),
):
    farmer = await db.get(Farmer, int(user.get("farmer_id")))
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    if payload.name is not None:
        cleaned_name = " ".join(payload.name.split())
        if len(cleaned_name) < 2:
            raise HTTPException(status_code=400, detail="Name must be at least 2 characters.")
        farmer.name = cleaned_name
    if payload.state is not None:
        cleaned_state = " ".join(payload.state.split())
        if len(cleaned_state) < 2:
            raise HTTPException(status_code=400, detail="State must be at least 2 characters.")
        farmer.state = cleaned_state
    if payload.district is not None:
        cleaned_dist = " ".join(payload.district.split())
        if len(cleaned_dist) < 2:
            raise HTTPException(status_code=400, detail="District must be at least 2 characters.")
        farmer.district = cleaned_dist
    if payload.tehsil is not None:
        farmer.tehsil = " ".join(payload.tehsil.split()) or None
    if payload.village is not None:
        farmer.village = " ".join(payload.village.split()) or None
    if payload.pin_code is not None:
        farmer.pin_code = str(payload.pin_code).strip() or None
    if payload.language_pref is not None:
        farmer.language_pref = payload.language_pref

    if farmer.name and farmer.state and farmer.district and not farmer.profile_completed_at:
        farmer.profile_completed_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(farmer)
    return _to_profile(farmer)


@router.post("/me/phone/request-otp")
async def request_phone_change_otp(
    payload: PhoneChangeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer"])),
):
    farmer = await db.get(Farmer, int(user.get("farmer_id")))
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    new_hash = hash_phone(payload.new_phone)
    if new_hash == farmer.phone_hash:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New mobile number is the same as your current number.")

    existing = (await db.execute(select(Farmer).where(Farmer.phone_hash == new_hash))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This mobile number is already linked to another farmer account.")

    otp_payload, otp, cleaned_phone = await request_otp_service(db, phone=payload.new_phone, request=request)
    comms = get_comms_provider()
    msg_text = f"किसानQ OTP: मोबाइल नंबर बदलने के लिए सत्यापन कोड {otp} है। यह {max(1, settings.OTP_TTL_SECONDS // 60)} मिनट के लिए मान्य है।"
    try:
        await comms.send_sms(db, cleaned_phone, msg_text)
    except Exception:
        pass
    return otp_payload


@router.post("/me/phone/verify")
async def verify_phone_change(
    payload: PhoneChangeVerify,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_role(["farmer"])),
):
    farmer = await db.get(Farmer, int(user.get("farmer_id")))
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found")

    new_hash = hash_phone(payload.new_phone)
    existing = (await db.execute(select(Farmer).where(Farmer.phone_hash == new_hash))).scalar_one_or_none()
    if existing and existing.id != farmer.id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This mobile number is already linked to another farmer account.")

    cleaned_phone = await verify_otp_service(db, phone=payload.new_phone, otp=payload.otp)
    old_masked = farmer.phone_masked
    farmer.phone_encrypted = encrypt_phone(cleaned_phone)
    farmer.phone_hash = hash_phone(cleaned_phone)
    farmer.phone_masked = mask_phone(cleaned_phone)

    await db.commit()
    await db.refresh(farmer)

    await log_audit(
        db=db,
        action="FARMER_PHONE_CHANGED",
        entity_type="FARMER",
        entity_id=str(farmer.id),
        details={"old_masked": old_masked, "new_masked": farmer.phone_masked},
        user_id=user.get("sub", f"farmer_{farmer.id}"),
    )

    access_token = create_access_token(
        {
            "sub": f"farmer_{farmer.id}",
            "phone": cleaned_phone,
            "role": UserRole.FARMER.value,
            "farmer_id": farmer.id,
            "name": farmer.name,
        }
    )

    return {
        "profile": _to_profile(farmer),
        "token": Token(
            access_token=access_token,
            token_type="bearer",
            role=UserRole.FARMER.value,
            username=farmer.name,
            farmer_id=farmer.id,
        ),
    }
