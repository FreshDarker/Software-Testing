from __future__ import annotations


def test_end_to_end_user_journey(client) -> None:
    home_response = client.get("/")
    signup_page = client.get("/signup")
    signin_page = client.get("/signin")

    assert home_response.status_code == 200
    assert "Career Opportunity Management" in home_response.text
    assert signup_page.status_code == 200
    assert signin_page.status_code == 200

    owner = client.post(
        "/api/auth/register",
        json={
            "email": "owner@example.com",
            "full_name": "Owner User",
            "password": "ownerpass",
        },
    )
    applicant = client.post(
        "/api/auth/register",
        json={
            "email": "applicant@example.com",
            "full_name": "Applicant User",
            "password": "applicantpass",
        },
    )
    owner_login = client.post(
        "/api/auth/login",
        data={"username": "owner@example.com", "password": "ownerpass"},
    )
    owner_token = owner_login.json()["access_token"]

    create_job = client.post(
        "/api/jobs",
        json={
            "title": "Backend Engineer",
            "description": "Build dependable APIs and maintain database quality.",
            "location": "Remote",
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    applicant_login = client.post(
        "/api/auth/login",
        data={"username": "applicant@example.com", "password": "applicantpass"},
    )
    applicant_token = applicant_login.json()["access_token"]
    jobs_response = client.get("/api/jobs")
    job_id = jobs_response.json()[0]["id"]
    apply_response = client.post(
        f"/api/jobs/{job_id}/apply",
        json={"cover_letter": "I enjoy building robust and well-tested backends."},
        headers={"Authorization": f"Bearer {applicant_token}"},
    )

    assert owner.status_code == 201
    assert applicant.status_code == 201
    assert create_job.status_code == 201
    assert jobs_response.status_code == 200
    assert len(jobs_response.json()) == 1
    assert apply_response.status_code == 201
    assert apply_response.json()["job_id"] == job_id


def test_signup_page_redirects_to_signin_after_success(client) -> None:
    response = client.post(
        "/signup",
        data={
            "email": "browser-user@example.com",
            "full_name": "Browser User",
            "password": "browserpass",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/signin"


def test_signin_page_redirects_to_homepage_for_job_posting(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "homepage@example.com",
            "full_name": "Homepage User",
            "password": "homepagepass",
        },
    )

    response = client.post(
        "/signin",
        data={
            "username": "homepage@example.com",
            "password": "homepagepass",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Welcome, Homepage User" in response.text
    assert "Post a Job" in response.text


def test_logged_in_user_can_post_job_from_homepage(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "poster@example.com",
            "full_name": "Poster User",
            "password": "posterpass",
        },
    )

    login_response = client.post(
        "/signin",
        data={
            "username": "poster@example.com",
            "password": "posterpass",
        },
        follow_redirects=True,
    )

    assert login_response.status_code == 200

    post_response = client.post(
        "/jobs",
        data={
            "title": "Frontend Tester",
            "description": "Test browser flows and improve usability across the site.",
            "location": "Remote",
        },
        follow_redirects=True,
    )

    assert post_response.status_code == 200
    assert "Frontend Tester" in post_response.text
    assert "Test browser flows and improve usability across the site." in post_response.text


def test_homepage_job_form_shows_validation_message_for_short_description(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "validation@example.com",
            "full_name": "Validation User",
            "password": "validationpass",
        },
    )
    client.post(
        "/signin",
        data={
            "username": "validation@example.com",
            "password": "validationpass",
        },
        follow_redirects=True,
    )

    response = client.post(
        "/jobs",
        data={
            "title": "Short Description Job",
            "description": "test",
            "location": "Remote",
        },
    )

    assert response.status_code == 400
    assert "Please enter a longer description" in response.text


def test_logged_in_user_can_log_out_from_homepage(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "logout@example.com",
            "full_name": "Logout User",
            "password": "logoutpass",
        },
    )
    client.post(
        "/signin",
        data={
            "username": "logout@example.com",
            "password": "logoutpass",
        },
        follow_redirects=True,
    )

    response = client.post("/logout", follow_redirects=True)

    assert response.status_code == 200
    assert "Career Opportunity Management" in response.text
    assert "Sign in" in response.text
    assert "Welcome, Logout User" not in response.text


def test_logged_in_user_can_apply_to_job_from_homepage(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "owner-html@example.com",
            "full_name": "Owner Html",
            "password": "ownerpass",
        },
    )
    client.post(
        "/api/auth/register",
        json={
            "email": "applicant-html@example.com",
            "full_name": "Applicant Html",
            "password": "applicantpass",
        },
    )

    owner_client = client
    owner_client.post(
        "/signin",
        data={
            "username": "owner-html@example.com",
            "password": "ownerpass",
        },
        follow_redirects=True,
    )
    owner_client.post(
        "/jobs",
        data={
            "title": "Manual QA Engineer",
            "description": "Work on exploratory testing and improve release confidence.",
            "location": "Hybrid",
        },
        follow_redirects=True,
    )
    owner_client.post("/logout", follow_redirects=True)

    applicant_response = client.post(
        "/signin",
        data={
            "username": "applicant-html@example.com",
            "password": "applicantpass",
        },
        follow_redirects=True,
    )

    assert applicant_response.status_code == 200
    assert "Apply" in applicant_response.text

    apply_response = client.post(
        "/jobs/1/apply",
        data={
            "cover_letter": "I am ready to improve test coverage and reliability for this role.",
        },
        follow_redirects=True,
    )

    assert apply_response.status_code == 200
    assert "Your application was submitted successfully." in apply_response.text


def test_owner_can_apply_to_own_job_from_homepage_more_than_once(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "owner-repeat@example.com",
            "full_name": "Owner Repeat",
            "password": "ownerpass",
        },
    )
    client.post(
        "/signin",
        data={
            "username": "owner-repeat@example.com",
            "password": "ownerpass",
        },
        follow_redirects=True,
    )
    client.post(
        "/jobs",
        data={
            "title": "Repeat Apply Role",
            "description": "This role can receive repeated applications from the same user.",
            "location": "Remote",
        },
        follow_redirects=True,
    )

    first_apply = client.post(
        "/jobs/1/apply",
        data={"cover_letter": "First application from the owner for this role."},
        follow_redirects=True,
    )
    second_apply = client.post(
        "/jobs/1/apply",
        data={"cover_letter": "Second application from the same owner for this role."},
        follow_redirects=True,
    )

    assert first_apply.status_code == 200
    assert second_apply.status_code == 200
    assert "Your application was submitted successfully." in second_apply.text


def test_owner_can_delete_job_from_homepage(client) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "delete-home@example.com",
            "full_name": "Delete Home",
            "password": "deletepass",
        },
    )
    client.post(
        "/signin",
        data={
            "username": "delete-home@example.com",
            "password": "deletepass",
        },
        follow_redirects=True,
    )

    created = client.post(
        "/jobs",
        data={
            "title": "Temporary Role",
            "description": "This posting should disappear after the delete button is clicked.",
            "location": "Remote",
        },
        follow_redirects=True,
    )
    assert "Temporary Role" in created.text

    deleted = client.post("/jobs/1/delete", follow_redirects=True)

    assert deleted.status_code == 200
    assert "Temporary Role" not in deleted.text
