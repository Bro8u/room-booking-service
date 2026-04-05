from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import bookings as bookings_repository
from app.repositories import slots as slots_repository
from app.services import conference as conference_service
from app.utils import utc_now


def create_booking(db: Session, data, current_user: dict):
    if current_user["role"] != "user":
        raise AppError(403, "FORBIDDEN", "only user can create booking")

    slot = slots_repository.get_by_id(db, data.slotId)
    if slot is None:
        raise AppError(404, "SLOT_NOT_FOUND", "slot not found")

    if slot.start < utc_now():
        raise AppError(400, "INVALID_REQUEST", "cannot book slot in the past")

    conference_link = None
    if data.createConferenceLink:
        conference_link = conference_service.create_conference_link(slot.id, current_user["id"])

    booking = bookings_repository.create_booking(
        db=db,
        slot_id=slot.id,
        user_id=current_user["id"],
        status="active",
        conference_link=conference_link,
    )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "SLOT_ALREADY_BOOKED", "slot is already booked")

    db.refresh(booking)
    return booking


def list_all_bookings(db: Session, current_user: dict, page: int, page_size: int):
    if current_user["role"] != "admin":
        raise AppError(403, "FORBIDDEN", "only admin can view all bookings")

    items, total = bookings_repository.list_all_paginated(db, page, page_size)
    return items, total


def list_my_bookings(db: Session, current_user: dict):
    if current_user["role"] != "user":
        raise AppError(403, "FORBIDDEN", "only user can view own bookings")

    return bookings_repository.list_user_future_bookings(db, current_user["id"], utc_now())


def cancel_booking(db: Session, booking_id, current_user: dict):
    if current_user["role"] != "user":
        raise AppError(403, "FORBIDDEN", "only user can cancel booking")

    booking = bookings_repository.get_by_id(db, booking_id)
    if booking is None:
        raise AppError(404, "BOOKING_NOT_FOUND", "booking not found")

    if booking.user_id != current_user["id"]:
        raise AppError(403, "FORBIDDEN", "cannot cancel another user's booking")

    if booking.status == "cancelled":
        return booking

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking
