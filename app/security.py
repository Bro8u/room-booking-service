import uuid

import jwt

from app.config import settings
from app.errors import AppError


def create_access_token(user_id: uuid.UUID, role: str) -> str:
    payload = {
        "user_id": str(user_id),
        "role": role,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    if "user_id" not in payload or "role" not in payload:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    return payload
