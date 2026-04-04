from datetime import datetime

from sqlalchemy.orm import Session

from app import models


def get_by_id(db: Session, slot_id):
    return db.query(models.Slot).filter(models.Slot.id == slot_id).first()


def list_by_room_and_range(db: Session, room_id, start_dt: datetime, end_dt: datetime):
    return (
        db.query(models.Slot)
        .filter(models.Slot.room_id == room_id)
        .filter(models.Slot.start >= start_dt)
        .filter(models.Slot.start < end_dt)
        .order_by(models.Slot.start.asc())
        .all()
    )


def create_many(db: Session, room_id, slot_pairs: list[tuple[datetime, datetime]]):
    created_slots = []
    for start_dt, end_dt in slot_pairs:
        slot = models.Slot(
            room_id=room_id,
            start=start_dt,
            end=end_dt,
        )
        db.add(slot)
        created_slots.append(slot)
    return created_slots
