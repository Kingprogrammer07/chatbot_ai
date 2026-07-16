"""Fernet round-trip + JWT round-trip."""
from __future__ import annotations

import pytest

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    decrypt_value,
    encrypt_value,
)


def test_fernet_roundtrip():
    plain = "secret-api-key-abc"
    token = encrypt_value(plain)
    assert token != plain
    assert decrypt_value(token) == plain


def test_fernet_empty():
    assert encrypt_value("") == ""
    assert decrypt_value("") == ""


def test_jwt_roundtrip():
    token = create_access_token("alice")
    payload = decode_access_token(token)
    assert payload["sub"] == "alice"


def test_jwt_invalid():
    with pytest.raises(UnauthorizedError):
        decode_access_token("not.a.token")
