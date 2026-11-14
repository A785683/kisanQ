import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional, Union, Any
from cryptography.fernet import Fernet
import jwt
from passlib.context import CryptContext
from backend.app.config import settings

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 32-byte Fernet key derivation for phone encryption
def _get_fernet() -> Fernet:
    # Deterministic Fernet key from secret
    raw_key = hashlib.sha256(settings.PHONE_ENCRYPTION_KEY.encode()).digest()
    b64_key = base64.urlsafe_b64encode(raw_key)
    return Fernet(b64_key)

def encrypt_phone(phone: str) -> str:
    cleaned = "".join(filter(str.isdigit, phone))[-10:]
    f = _get_fernet()
    return f.encrypt(cleaned.encode()).decode()

def decrypt_phone(encrypted_phone: str) -> str:
    try:
        f = _get_fernet()
        return f.decrypt(encrypted_phone.encode()).decode()
    except Exception:
        return "0000000000"

def hash_phone(phone: str) -> str:
    cleaned = "".join(filter(str.isdigit, phone))[-10:]
    return hashlib.sha256((cleaned + settings.SECRET_KEY).encode()).hexdigest()

def mask_phone(phone: str) -> str:
    cleaned = "".join(filter(str.isdigit, phone))[-10:]
    if len(cleaned) >= 4:
        return "XXXXXX" + cleaned[-4:]
    return "XXXXXX0000"

import bcrypt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pwd_bytes = plain_password[:72].encode("utf-8")
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    pwd_bytes = password[:72].encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None
