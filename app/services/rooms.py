from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import rooms as rooms_repository


def list_rooms(db: Session):
    return rooms_repository.list_rooms(db)


def create_room(db: Session, data):
    name = data.name.strip()
    if not name:
        raise AppError(400, "INVALID_REQUEST", "name is required")

    if data.capacity is not None and data.capacity <= 0:
        raise AppError(400, "INVALID_REQUEST", "capacity must be greater than zero")

    room = rooms_repository.create_room(db, name, data.description, data.capacity)
    db.commit()
    db.refresh(room)
    return room
