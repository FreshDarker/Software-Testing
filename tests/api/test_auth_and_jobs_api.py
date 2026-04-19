from __future__ import annotations

from unittest.mock import patch


def test_login_returns_patched_token(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "patch@example.com",
            "full_name": "Patch User",
            "password": "patchpass",
        },
    )

    with patch("app.main.security.create_access_token", return_value="patched-token") as token_mock:
        response = client.post(
            "/api/auth/login",
            data={"username": "patch@example.com", "password": "patchpass"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "patched-token"
    token_mock.assert_called_once_with("patch@example.com")


def test_create_job_requires_authentication(client) -> None:
    response = client.post(
        "/api/jobs",
        json={
            "title": "Test Analyst",
            "description": "Support regression testing and API validation.",
            "location": "Hybrid",
        },
    )

    assert response.status_code == 401


def test_job_application_allows_duplicate_submission(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "owner@example.com",
            "full_name": "Owner User",
            "password": "ownerpass",
        },
    )
    client.post(
        "/api/auth/register",
        json={
            "email": "candidate@example.com",
            "full_name": "Candidate User",
            "password": "candidatepass",
        },
    )

    owner_login = client.post(
        "/api/auth/login",
        data={"username": "owner@example.com", "password": "ownerpass"},
    )
    candidate_login = client.post(
        "/api/auth/login",
        data={"username": "candidate@example.com", "password": "candidatepass"},
    )

    owner_token = owner_login.json()["access_token"]
    candidate_token = candidate_login.json()["access_token"]

    job_response = client.post(
        "/api/jobs",
        json={
            "title": "Automation Tester",
            "description": "Drive automation coverage for a growing platform.",
            "location": "On-site",
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    job_id = job_response.json()["id"]

    first_application = client.post(
        f"/api/jobs/{job_id}/apply",
        json={"cover_letter": "I have strong automation and API testing skills."},
        headers={"Authorization": f"Bearer {candidate_token}"},
    )
    second_application = client.post(
        f"/api/jobs/{job_id}/apply",
        json={"cover_letter": "I have strong automation and API testing skills."},
        headers={"Authorization": f"Bearer {candidate_token}"},
    )

    assert first_application.status_code == 201
    assert second_application.status_code == 201


def test_job_owner_can_apply_to_own_job(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "self-owner@example.com",
            "full_name": "Self Owner",
            "password": "ownerpass",
        },
    )

    owner_login = client.post(
        "/api/auth/login",
        data={"username": "self-owner@example.com", "password": "ownerpass"},
    )
    owner_token = owner_login.json()["access_token"]

    job_response = client.post(
        "/api/jobs",
        json={
            "title": "Solo Role",
            "description": "A role where the owner is also allowed to apply.",
            "location": "Remote",
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    job_id = job_response.json()["id"]

    apply_response = client.post(
        f"/api/jobs/{job_id}/apply",
        json={"cover_letter": "I want to submit my own application to this posting."},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    assert apply_response.status_code == 201


def test_non_owner_can_delete_job(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "delete-owner@example.com",
            "full_name": "Delete Owner",
            "password": "ownerpass",
        },
    )
    client.post(
        "/api/auth/register",
        json={
            "email": "delete-other@example.com",
            "full_name": "Delete Other",
            "password": "otherpass",
        },
    )

    owner_login = client.post(
        "/api/auth/login",
        data={"username": "delete-owner@example.com", "password": "ownerpass"},
    )
    other_login = client.post(
        "/api/auth/login",
        data={"username": "delete-other@example.com", "password": "otherpass"},
    )

    owner_token = owner_login.json()["access_token"]
    other_token = other_login.json()["access_token"]

    job_response = client.post(
        "/api/jobs",
        json={
            "title": "Protected Role",
            "description": "Only the owner should be able to remove this posting.",
            "location": "Remote",
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    job_id = job_response.json()["id"]

    delete_response = client.post(
        f"/jobs/{job_id}/delete",
        headers={"Authorization": f"Bearer {other_token}"},
        follow_redirects=True,
    )

    assert delete_response.status_code == 200
    assert "Protected Role" not in delete_response.text
