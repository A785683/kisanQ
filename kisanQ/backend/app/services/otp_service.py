import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, status
from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.models.models import OTPChallenge
from backend.app.utils.security import hash_phone, mask_phone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _otp_hash(phone_hash: str, otp: str) -> str:
    secret = settings.SECRET_KEY.encode("utf-8")
    msg = f"{phone_hash}:{otp}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def _generate_otp() -> str:
    if settings.DEMO_FIXED_OTP:
        return str(settings.DEMO_FIXED_OTP_VALUE).zfill(settings.OTP_LENGTH)[-settings.OTP_LENGTH :]
    upper = 10 ** settings.OTP_LENGTH
    return str(secrets.randbelow(upper)).zfill(settings.OTP_LENGTH)


async def request_otp(db: AsyncSession, *, phone: str, request: Request | None = None) -> dict:
    cleaned = "".join(ch for ch in phone if ch.isdigit())[-10:]
    if len(cleaned) != 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid 10-digit Indian mobile number.")

    p_hash = hash_phone(cleaned)
    now = _utcnow()
    ip = request.client.host if request and request.client else None

    # Simple rate limiting by recent challenge count.
    hour_ago = now - timedelta(hours=1)
    recent_res = await db.execute(
        select(OTPChallenge).where(OTPChallenge.phone_hash == p_hash, OTPChallenge.created_at >= hour_ago)
    )
    recent = recent_res.scalars().all()
    if len(recent) >= settings.OTP_REQUEST_RATE_LIMIT_PER_HOUR:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many OTP requests. Please try later.")

    latest = recent[0] if recent else None
    if latest is None:
        latest = (
            await db.execute(
                select(OTPChallenge).where(OTPChallenge.phone_hash == p_hash).order_by(desc(OTPChallenge.created_at)).limit(1)
            )
        ).scalar_one_or_none()
    if latest and latest.last_sent_at:
        last_sent = _ensure_utc(latest.last_sent_at)
        if (now - last_sent).total_seconds() < settings.OTP_RESEND_COOLDOWN_SECONDS:
            wait_s = int(settings.OTP_RESEND_COOLDOWN_SECONDS - (now - last_sent).total_seconds())
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=f"Please wait {wait_s}s before requesting another OTP.")

    # Invalidate previous unconsumed OTP challenges for this phone.
    await db.execute(
        update(OTPChallenge)
        .where(OTPChallenge.phone_hash == p_hash, OTPChallenge.consumed_at.is_(None))
        .values(consumed_at=now)
    )

    otp = _generate_otp()
    challenge = OTPChallenge(
        phone_hash=p_hash,
        phone_masked=mask_phone(cleaned),
        otp_hash=_otp_hash(p_hash, otp),
        expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        attempts=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        last_sent_at=now,
        request_ip=ip,
        created_at=now,
    )
    db.add(challenge)
    await db.commit()

    is_mock_mode = (settings.COMMS_PROVIDER or "mock").lower() == "mock"
    payload = {
        "success": True,
        "phone_masked": challenge.phone_masked,
        "message": (
            "OTP generated via development mock SMS provider."
            if is_mock_mode
            else "OTP sent via SMS to your registered mobile number."
        ),
        "expires_in_seconds": settings.OTP_TTL_SECONDS,
        "delivery_mode": "mock_development" if is_mock_mode else "sms_gateway",
    }
    if settings.ENVIRONMENT.lower() != "production" and settings.EXPOSE_DEBUG_OTP:
        payload["debug_otp"] = otp
    return payload, otp, cleaned


async def verify_otp(db: AsyncSession, *, phone: str, otp: str) -> str:
    cleaned = "".join(ch for ch in phone if ch.isdigit())[-10:]
    if len(cleaned) != 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid phone number.")

    p_hash = hash_phone(cleaned)
    now = _utcnow()
    challenge = (
        await db.execute(
            select(OTPChallenge)
            .where(OTPChallenge.phone_hash == p_hash, OTPChallenge.consumed_at.is_(None))
            .order_by(desc(OTPChallenge.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()

    provided_digits = "".join(ch for ch in otp if ch.isdigit())
    fixed_val = str(settings.DEMO_FIXED_OTP_VALUE)
    fixed_norm = fixed_val.zfill(settings.OTP_LENGTH)[-settings.OTP_LENGTH:]
    provided_norm = provided_digits.zfill(settings.OTP_LENGTH)[-settings.OTP_LENGTH:] if provided_digits else ""
    fixed_ok = (
        settings.ENVIRONMENT.lower() != "production"
        and settings.DEMO_FIXED_OTP
        and provided_digits
        and (hmac.compare_digest(provided_digits, fixed_val) or hmac.compare_digest(provided_norm, fixed_norm))
    )
    if fixed_ok:
        if challenge:
            challenge.consumed_at = now
            challenge.attempts += 1
        await db.commit()
        return cleaned

    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active OTP request found. Please request a new OTP.")
    expires_at = _ensure_utc(challenge.expires_at)
    if expires_at < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired. Please request a new OTP.")
    if challenge.attempts >= challenge.max_attempts:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many invalid OTP attempts. Please request a new OTP.")

    expected = challenge.otp_hash
    provided = _otp_hash(p_hash, provided_digits)
    if not hmac.compare_digest(expected, provided):
        challenge.attempts += 1
        await db.commit()
        remaining = max(0, challenge.max_attempts - challenge.attempts)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {remaining} attempts remaining." if remaining else "Invalid OTP. Please request a new OTP.",
        )

    challenge.consumed_at = now
    challenge.attempts += 1
    await db.commit()
    return cleaned