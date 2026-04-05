import uuid
from datetime import timedelta

import pytest

from app import models, schemas
from app.config import settings
from app.errors import AppError
from app.services import bookings as bookings_service
from app.utils import utc_now


def create_user(db_session, role: str = "user", user_id=None, email: str | None = None):
    if user_id is None:
        user_id = uuid.uuid4()
    if email is None:
        email = f"{user_id}@example.com"

    user = models.User(
        id=user_id,
        email=email,
        role=role,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def create_room(db_session, name: str = "Room A"):
    room = models.Room(name=name)
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


def create_slot(db_session, room_id, start, end):
    slot = models.Slot(
        room_id=room_id,
        start=start,
        end=end,
    )
    db_session.add(slot)
    db_session.commit()
    db_session.refresh(slot)
    return slot


def create_booking(db_session, slot_id, user_id, status: str = "active"):
    booking = models.Booking(
        slot_id=slot_id,
        user_id=user_id,
        status=status,
        conference_link=None,
    )
    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)
    return booking


def test_booking_create_success(db_session):
    user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)

    data = schemas.BookingCreateRequest(slotId=slot.id, createConferenceLink=True)
    booking = bookings_service.create_booking(
        db_session,
        data,
        {"id": user.id, "role": user.role, "email": user.email},
    )

    assert booking.status == "active"
    assert booking.slot_id == slot.id
    assert booking.user_id == user.id
    assert booking.conference_link is not None
    assert booking.conference_link.startswith("https://conference.local/")


def test_booking_create_fails_when_conference_service_is_unavailable(db_session, monkeypatch):
    user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)

    monkeypatch.setattr(settings, "conference_service_fail", True)

    data = schemas.BookingCreateRequest(slotId=slot.id, createConferenceLink=True)

    with pytest.raises(AppError) as exc:
        bookings_service.create_booking(
            db_session,
            data,
            {"id": user.id, "role": user.role, "email": user.email},
        )

    assert exc.value.status_code == 503
    assert exc.value.code == "CONFERENCE_SERVICE_UNAVAILABLE"
    assert db_session.query(models.Booking).count() == 0


def test_booking_create_fails_if_slot_in_past(db_session):
    user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() - timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)

    data = schemas.BookingCreateRequest(slotId=slot.id, createConferenceLink=False)

    with pytest.raises(AppError) as exc:
        bookings_service.create_booking(
            db_session,
            data,
            {"id": user.id, "role": user.role, "email": user.email},
        )

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_booking_create_fails_if_admin_tries(db_session):
    admin = create_user(db_session, role="admin")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)

    data = schemas.BookingCreateRequest(slotId=slot.id, createConferenceLink=False)

    with pytest.raises(AppError) as exc:
        bookings_service.create_booking(
            db_session,
            data,
            {"id": admin.id, "role": admin.role, "email": admin.email},
        )

    assert exc.value.status_code == 403
    assert exc.value.code == "FORBIDDEN"


def test_booking_create_fails_if_slot_already_booked(db_session):
    first_user = create_user(db_session, role="user")
    second_user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)

    create_booking(db_session, slot.id, first_user.id, status="active")

    data = schemas.BookingCreateRequest(slotId=slot.id, createConferenceLink=False)

    with pytest.raises(AppError) as exc:
        bookings_service.create_booking(
            db_session,
            data,
            {"id": second_user.id, "role": second_user.role, "email": second_user.email},
        )

    assert exc.value.status_code == 409
    assert exc.value.code == "SLOT_ALREADY_BOOKED"


def test_cancel_own_booking_success(db_session):
    user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)
    booking = create_booking(db_session, slot.id, user.id, status="active")

    cancelled = bookings_service.cancel_booking(
        db_session,
        booking.id,
        {"id": user.id, "role": user.role, "email": user.email},
    )

    assert cancelled.status == "cancelled"


def test_cancel_already_cancelled_booking_is_idempotent(db_session):
    user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)
    booking = create_booking(db_session, slot.id, user.id, status="cancelled")

    cancelled = bookings_service.cancel_booking(
        db_session,
        booking.id,
        {"id": user.id, "role": user.role, "email": user.email},
    )

    assert cancelled.status == "cancelled"
    assert cancelled.id == booking.id


def test_cancel_foreign_booking_returns_403(db_session):
    first_user = create_user(db_session, role="user")
    second_user = create_user(db_session, role="user")
    room = create_room(db_session)
    start = utc_now() + timedelta(days=1)
    end = start + timedelta(minutes=30)
    slot = create_slot(db_session, room.id, start, end)
    booking = create_booking(db_session, slot.id, first_user.id, status="active")

    with pytest.raises(AppError) as exc:
        bookings_service.cancel_booking(
            db_session,
            booking.id,
            {"id": second_user.id, "role": second_user.role, "email": second_user.email},
        )

    assert exc.value.status_code == 403
    assert exc.value.code == "FORBIDDEN"


def test_bookings_my_returns_only_future_bookings(db_session):
    user = create_user(db_session, role="user")
    another_user = create_user(db_session, role="user")
    room = create_room(db_session)

    future_start_one = utc_now() + timedelta(days=1)
    future_slot_one = create_slot(db_session, room.id, future_start_one, future_start_one + timedelta(minutes=30))
    future_booking_one = create_booking(db_session, future_slot_one.id, user.id, status="active")

    future_start_two = utc_now() + timedelta(days=2)
    future_slot_two = create_slot(db_session, room.id, future_start_two, future_start_two + timedelta(minutes=30))
    future_booking_two = create_booking(db_session, future_slot_two.id, user.id, status="cancelled")

    past_start = utc_now() - timedelta(days=1)
    past_slot = create_slot(db_session, room.id, past_start, past_start + timedelta(minutes=30))
    create_booking(db_session, past_slot.id, user.id, status="active")

    other_future_start = utc_now() + timedelta(days=3)
    other_future_slot = create_slot(db_session, room.id, other_future_start, other_future_start + timedelta(minutes=30))
    create_booking(db_session, other_future_slot.id, another_user.id, status="active")

    bookings = bookings_service.list_my_bookings(
        db_session,
        {"id": user.id, "role": user.role, "email": user.email},
    )

    returned_ids = {booking.id for booking in bookings}
    assert future_booking_one.id in returned_ids
    assert future_booking_two.id in returned_ids
    assert len(bookings) == 2


def test_bookings_list_pagination(db_session):
    admin = create_user(db_session, role="admin")
    booking_user = create_user(db_session, role="user")
    room = create_room(db_session)

    for index in range(25):
        start = utc_now() + timedelta(days=1, minutes=index * 30)
        end = start + timedelta(minutes=30)
        slot = create_slot(db_session, room.id, start, end)
        create_booking(db_session, slot.id, booking_user.id, status="active")

    bookings, total = bookings_service.list_all_bookings(
        db_session,
        {"id": admin.id, "role": admin.role, "email": admin.email},
        page=2,
        page_size=10,
    )

    assert total == 25
    assert len(bookings) == 10
