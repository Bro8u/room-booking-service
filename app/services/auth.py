import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import users as users_repository
from app.security import create_access_token, hash_password, verify_password


ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000002")

ADMIN_EMAIL = "admin@example.com"
USER_EMAIL = "user@example.com"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register(db: Session, data):
    email = normalize_email(data.email)
    if not email:
        raise AppError(400, "INVALID_REQUEST", "email is required")

    existing_user = users_repository.get_by_email(db, email)
    if existing_user is not None:
        raise AppError(409, "EMAIL_ALREADY_EXISTS", "email already exists")

    password_hash, password_salt = hash_password(data.password)

    user = users_repository.create_user(
        db=db,
        email=email,
        role="user",
        password_hash=password_hash,
        password_salt=password_salt,
    )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "EMAIL_ALREADY_EXISTS", "email already exists")

    db.refresh(user)
    return user


def login(db: Session, data) -> str:
    email = normalize_email(data.email)
    user = users_repository.get_by_email(db, email)

    if user is None or not verify_password(data.password, user.password_hash, user.password_salt):
        raise AppError(401, "INVALID_CREDENTIALS", "invalid email or password")

    return create_access_token(user.id, user.role)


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
