from sqlalchemy.orm import Session

from app import models


def get_by_id(db: Session, user_id):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def create_or_update_dummy_user(db: Session, user_id, email: str, role: str):
    user = get_by_id(db, user_id)
    if user is None:
        user = get_by_email(db, email)

    if user is None:
        user = models.User(
            id=user_id,
            email=email,
            role=role,
        )
        db.add(user)
        return user

    user.email = email
    user.role = role
    return user
