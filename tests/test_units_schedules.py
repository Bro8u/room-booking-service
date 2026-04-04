import uuid
from datetime import time, timedelta

import pytest

from app import models, schemas
from app.errors import AppError
from app.services import schedules as schedules_service
from app.services import slots as slots_service
from app.utils import utc_now


def create_room(db_session, name: str = "Room A"):
    room = models.Room(name=name)
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


def test_schedule_validation_bad_days_of_week(db_session):
    room = create_room(db_session)
    data = schemas.ScheduleCreateRequest(
        roomId=room.id,
        daysOfWeek=[0, 8],
        startTime=time(9, 0),
        endTime=time(11, 0),
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_schedule_validation_bad_time_range(db_session):
    room = create_room(db_session)
    data = schemas.ScheduleCreateRequest(
        roomId=room.id,
        daysOfWeek=[1, 2],
        startTime=time(11, 0),
        endTime=time(10, 30),
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_schedule_validation_bad_30_minute_alignment(db_session):
    room = create_room(db_session)
    data = schemas.ScheduleCreateRequest(
        roomId=room.id,
        daysOfWeek=[1, 2],
        startTime=time(9, 15),
        endTime=time(11, 0),
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_slot_generation_for_one_date(db_session):
    room = create_room(db_session)
    target_date = (utc_now() + timedelta(days=1)).date()

    data = schemas.ScheduleCreateRequest(
        roomId=room.id,
        daysOfWeek=[target_date.isoweekday()],
        startTime=time(9, 0),
        endTime=time(11, 0),
    )

    schedules_service.create_schedule(db_session, room.id, data)
    slots = slots_service.list_available_slots(db_session, room.id, target_date)

    assert len(slots) == 4
    assert slots[0].start.hour == 9
    assert slots[0].start.minute == 0
    assert slots[3].start.hour == 10
    assert slots[3].start.minute == 30
    assert all(slot.room_id == room.id for slot in slots)


def test_slots_list_returns_empty_when_no_schedule(db_session):
    room = create_room(db_session)
    target_date = (utc_now() + timedelta(days=1)).date()

    slots = slots_service.list_available_slots(db_session, room.id, target_date)

    assert slots == []
