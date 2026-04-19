from __future__ import annotations

from typing import Generator

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import models
from app.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_db(request: Request) -> Generator[Session, None, None]:
    with request.app.state.db.session() as session:
        yield session


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    token: str | None = Depends(oauth2_scheme),
) -> models.User:
    token_value = request.cookies.get("access_token") or token
    if not token_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return resolve_user_from_token(db, token_value)


def get_optional_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> models.User | None:
    token_value = request.cookies.get("access_token")
    if not token_value:
        return None
    try:
        return resolve_user_from_token(db, token_value)
    except HTTPException:
        return None


def resolve_user_from_token(db: Session, token: str) -> models.User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        email = decode_access_token(token)
    except ValueError as exc:
        raise credentials_error from exc

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_error
    return user
