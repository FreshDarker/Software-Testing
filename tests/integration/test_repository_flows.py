from __future__ import annotations

from app import schemas, services


def test_services_persist_users_jobs_and_applications(client) -> None:
    with client.app.state.db.session() as db:
        owner = services.register_user(
            db,
            schemas.UserCreate(
                email="owner@example.com",
                full_name="Owner User",
                password="ownerpass",
            ),
        )
        applicant = services.register_user(
            db,
            schemas.UserCreate(
                email="applicant@example.com",
                full_name="Applicant User",
                password="applicantpass",
            ),
        )
        job = services.create_job(
            db,
            owner,
            schemas.JobCreate(
                title="QA Engineer",
                description="Lead test strategy for our web platform.",
                location="Prishtina",
            ),
        )
        application = services.apply_to_job(
            db,
            applicant,
            job.id,
            schemas.ApplicationCreate(
                cover_letter="I can improve reliability across the full stack.",
            ),
        )

        jobs = services.list_jobs(db)

    assert owner.id is not None
    assert applicant.id is not None
    assert len(jobs) == 1
    assert jobs[0].title == "QA Engineer"
    assert application.job_id == job.id
    assert application.user_id == applicant.id
