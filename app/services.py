from __future__ import annotations

from sqlalchemy.orm import Session

from app import models, schemas
from app.security import get_password_hash, verify_password


class ServiceError(ValueError):
    """Raised when a business rule prevents an action."""


def register_user(db: Session, payload: schemas.UserCreate) -> models.User:
    existing_user = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing_user:
        raise ServiceError("A user with this email already exists.")

    user = models.User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=get_password_hash(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> models.User | None:
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


def create_job(db: Session, owner: models.User, payload: schemas.JobCreate) -> models.Job:
    job = models.Job(
        title=payload.title,
        description=payload.description,
        location=payload.location,
        owner_id=owner.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def list_jobs(db: Session) -> list[models.Job]:
    return db.query(models.Job).order_by(models.Job.id.asc()).all()


def delete_job(db: Session, current_user: models.User, job_id: int) -> None:
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if job is None:
        raise ServiceError("The requested job does not exist.")

    db.delete(job)
    db.commit()


def apply_to_job(
    db: Session,
    current_user: models.User,
    job_id: int,
    payload: schemas.ApplicationCreate,
) -> models.Application:
    job = db.query(models.Job).filter(models.Job.id == job_id).first()
    if job is None:
        raise ServiceError("The requested job does not exist.")

    application = models.Application(
        cover_letter=payload.cover_letter,
        user_id=current_user.id,
        job_id=job_id,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
