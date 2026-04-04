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


def build_schedule_request(room_id, days):
    return schemas.ScheduleCreateRequest(
        roomId=room_id,
        days=[schemas.ScheduleDayRequest(**day) for day in days],
    )


def test_schedule_create_success_with_multiple_days_and_multiple_intervals(db_session):
    room = create_room(db_session)
    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": 3,
                "intervals": [
                    {"startTime": time(15, 0), "endTime": time(17, 0)},
                    {"startTime": time(10, 0), "endTime": time(13, 0)},
                ],
            },
            {
                "dayOfWeek": 1,
                "intervals": [
                    {"startTime": time(9, 0), "endTime": time(12, 0)},
                    {"startTime": time(14, 0), "endTime": time(18, 0)},
                ],
            },
        ],
    )

    schedule, schedule_intervals = schedules_service.create_schedule(db_session, room.id, data)

    assert schedule.room_id == room.id
    assert schedule.days_of_week == [1, 3]
    assert len(schedule_intervals) == 4
    assert [item.day_of_week for item in schedule_intervals] == [1, 1, 3, 3]
    assert schedule_intervals[0].start_time == time(9, 0)
    assert schedule_intervals[1].start_time == time(14, 0)
    assert schedule_intervals[2].start_time == time(10, 0)
    assert schedule_intervals[3].start_time == time(15, 0)


def test_schedule_validation_repeated_day_of_week(db_session):
    room = create_room(db_session)
    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": 1,
                "intervals": [{"startTime": time(9, 0), "endTime": time(12, 0)}],
            },
            {
                "dayOfWeek": 1,
                "intervals": [{"startTime": time(14, 0), "endTime": time(18, 0)}],
            },
        ],
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_schedule_validation_empty_intervals(db_session):
    room = create_room(db_session)
    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": 1,
                "intervals": [],
            }
        ],
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_schedule_validation_overlapping_intervals(db_session):
    room = create_room(db_session)
    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": 1,
                "intervals": [
                    {"startTime": time(9, 0), "endTime": time(12, 0)},
                    {"startTime": time(11, 30), "endTime": time(13, 0)},
                ],
            }
        ],
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_schedule_validation_bad_time_range(db_session):
    room = create_room(db_session)
    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": 1,
                "intervals": [{"startTime": time(11, 0), "endTime": time(9, 15)}],
            }
        ],
    )

    with pytest.raises(AppError) as exc:
        schedules_service.create_schedule(db_session, room.id, data)

    assert exc.value.status_code == 400
    assert exc.value.code == "INVALID_REQUEST"


def test_slot_generation_for_date_with_multiple_intervals(db_session):
    room = create_room(db_session)
    target_date = (utc_now() + timedelta(days=1)).date()

    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": target_date.isoweekday(),
                "intervals": [
                    {"startTime": time(9, 10), "endTime": time(12, 0)},
                    {"startTime": time(14, 5), "endTime": time(15, 40)},
                ],
            }
        ],
    )

    schedules_service.create_schedule(db_session, room.id, data)
    slots = slots_service.list_available_slots(db_session, room.id, target_date)

    assert len(slots) == 8
    assert slots[0].start.hour == 9
    assert slots[0].start.minute == 10
    assert slots[4].start.hour == 11
    assert slots[4].start.minute == 10
    assert slots[5].start.hour == 14
    assert slots[5].start.minute == 5
    assert slots[7].start.hour == 15
    assert slots[7].start.minute == 5


def test_slots_list_returns_empty_when_day_not_in_schedule(db_session):
    room = create_room(db_session)
    target_date = (utc_now() + timedelta(days=1)).date()
    other_day = 1

    if other_day == target_date.isoweekday():
        other_day = 2

    data = build_schedule_request(
        room.id,
        [
            {
                "dayOfWeek": other_day,
                "intervals": [{"startTime": time(9, 0), "endTime": time(11, 0)}],
            }
        ],
    )

    schedules_service.create_schedule(db_session, room.id, data)
    slots = slots_service.list_available_slots(db_session, room.id, target_date)

    assert slots == []


def test_slots_list_returns_empty_when_no_schedule(db_session):
    room = create_room(db_session)
    target_date = (utc_now() + timedelta(days=1)).date()

    slots = slots_service.list_available_slots(db_session, room.id, target_date)

    assert slots == []
