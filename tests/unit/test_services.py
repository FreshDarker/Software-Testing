from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app import schemas, services


def test_register_user_hashes_password_before_persisting() -> None:
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    payload = schemas.UserCreate(
        email="new@example.com",
        full_name="New User",
        password="secret123",
    )

    with patch("app.services.get_password_hash", return_value="hashed-secret") as hash_mock:
        user = services.register_user(db, payload)

    hash_mock.assert_called_once_with("secret123")
    assert user.email == "new@example.com"
    assert user.password_hash == "hashed-secret"
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(user)


def test_register_user_rejects_duplicate_email() -> None:
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = object()
    payload = schemas.UserCreate(
        email="existing@example.com",
        full_name="Existing User",
        password="secret123",
    )

    with pytest.raises(services.ServiceError, match="already exists"):
        services.register_user(db, payload)


def test_apply_to_job_allows_duplicate_application() -> None:
    db = MagicMock()
    current_user = MagicMock(id=3)
    job = MagicMock(id=7, owner_id=2)
    db.query.return_value.filter.return_value.first.return_value = job

    payload = schemas.ApplicationCreate(cover_letter="I would love to contribute here.")
    application = services.apply_to_job(db, current_user, 7, payload)

    assert application.job_id == 7
    assert application.user_id == 3
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(application)


def test_delete_job_removes_owner_job() -> None:
    db = MagicMock()
    current_user = MagicMock(id=4)
    job = MagicMock(id=9, owner_id=4)
    db.query.return_value.filter.return_value.first.return_value = job

    services.delete_job(db, current_user, 9)

    db.delete.assert_called_once_with(job)
    db.commit.assert_called_once()
