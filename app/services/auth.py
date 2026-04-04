import uuid

from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import users as users_repository
from app.security import create_access_token


ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000002")

ADMIN_EMAIL = "admin@example.com"
USER_EMAIL = "user@example.com"


def dummy_login(db: Session, role: str) -> str:
    if role == "admin":
        user = users_repository.create_or_update_dummy_user(db, ADMIN_ID, ADMIN_EMAIL, "admin")
    elif role == "user":
        user = users_repository.create_or_update_dummy_user(db, USER_ID, USER_EMAIL, "user")
    else:
        raise AppError(400, "INVALID_REQUEST", "role must be admin or user")

    db.commit()
    db.refresh(user)

    return create_access_token(user.id, user.role)
