import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import models
from app.db import SessionLocal
from app.errors import AppError
from app.security import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    payload = decode_access_token(credentials.credentials)

    try:
        user_id = uuid.UUID(payload["user_id"])
    except ValueError:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    return {
        "id": user.id,
        "role": user.role,
        "email": user.email,
    }
