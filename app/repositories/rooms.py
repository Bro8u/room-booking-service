from sqlalchemy.orm import Session

from app import models


def list_rooms(db: Session):
    return db.query(models.Room).order_by(models.Room.created_at.desc()).all()


def get_by_id(db: Session, room_id):
    return db.query(models.Room).filter(models.Room.id == room_id).first()


def create_room(db: Session, name: str, description: str | None, capacity: int | None):
    room = models.Room(
        name=name,
        description=description,
        capacity=capacity,
    )
    db.add(room)
    return room
