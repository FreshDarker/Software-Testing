from __future__ import annotations

import pytest

from app.security import create_access_token, decode_access_token, get_password_hash, verify_password


def test_password_hash_round_trip() -> None:
    hashed_password = get_password_hash("strong-password")

    assert hashed_password != "strong-password"
    assert verify_password("strong-password", hashed_password) is True


def test_decode_access_token_returns_subject() -> None:
    token = create_access_token("student@example.com")

    assert decode_access_token(token) == "student@example.com"


def test_decode_access_token_rejects_invalid_values() -> None:
    with pytest.raises(ValueError):
        decode_access_token("invalid-token")
