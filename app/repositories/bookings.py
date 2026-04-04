from sqlalchemy.orm import Session

from app import models


def get_by_id(db: Session, booking_id):
    return db.query(models.Booking).filter(models.Booking.id == booking_id).first()


def create_booking(db: Session, slot_id, user_id, status: str, conference_link: str | None):
    booking = models.Booking(
        slot_id=slot_id,
        user_id=user_id,
        status=status,
        conference_link=conference_link,
    )
    db.add(booking)
    return booking


def list_active_slot_ids(db: Session, slot_ids: list):
    if not slot_ids:
        return set()

    rows = (
        db.query(models.Booking.slot_id)
        .filter(models.Booking.slot_id.in_(slot_ids))
        .filter(models.Booking.status == "active")
        .all()
    )
    return {row[0] for row in rows}


def list_all_paginated(db: Session, page: int, page_size: int):
    total = db.query(models.Booking).count()
    items = (
        db.query(models.Booking)
        .order_by(models.Booking.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def list_user_future_bookings(db: Session, user_id, now_value):
    return (
        db.query(models.Booking)
        .join(models.Slot, models.Slot.id == models.Booking.slot_id)
        .filter(models.Booking.user_id == user_id)
        .filter(models.Slot.start >= now_value)
        .order_by(models.Slot.start.asc(), models.Booking.created_at.desc())
        .all()
    )
