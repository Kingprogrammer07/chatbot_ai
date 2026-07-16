"""Crypto helpers — Fernet (symmetric, for stored API auth values) + JWT."""
from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError, ValidationError


def _fernet() -> Fernet:
    settings = get_settings()
    key = settings.FERNET_KEY
    if not key:
        raise ValidationError("FERNET_KEY not configured")
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception as e:
        raise ValidationError(f"Invalid FERNET_KEY: {e}") from e


def encrypt_value(plaintext: str) -> str:
    if not plaintext:  # None or empty — nothing to encrypt (mirrors decrypt_value)
        return ""
    token = _fernet().encrypt(plaintext.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_value(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as e:
        raise ValidationError("Cannot decrypt — invalid token or wrong key") from e


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(
        minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES
    )
    payload = {"sub": subject, "exp": expire, "iat": datetime.now(UTC)}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as e:
        raise UnauthorizedError("Token expired") from e
    except jwt.InvalidTokenError as e:
        raise UnauthorizedError("Invalid token") from e


def generate_fernet_key() -> str:
    return base64.urlsafe_b64encode(Fernet.generate_key()).decode().rstrip("=")
