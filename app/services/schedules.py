from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import rooms as rooms_repository
from app.repositories import schedules as schedules_repository
from app.utils import is_30_minute_aligned


def normalize_days_of_week(days_of_week: list[int]) -> list[int]:
    normalized = sorted(set(days_of_week))
    if not normalized:
        raise AppError(400, "INVALID_REQUEST", "daysOfWeek cannot be empty")

    for day in normalized:
        if day < 1 or day > 7:
            raise AppError(400, "INVALID_REQUEST", "daysOfWeek must contain values from 1 to 7")

    return normalized


def validate_time_range(start_time, end_time) -> None:
    if not is_30_minute_aligned(start_time) or not is_30_minute_aligned(end_time):
        raise AppError(400, "INVALID_REQUEST", "time values must be aligned to 30 minutes")

    if end_time <= start_time:
        raise AppError(400, "INVALID_REQUEST", "endTime must be greater than startTime")


def create_schedule(db: Session, room_id, data):
    if data.roomId != room_id:
        raise AppError(400, "INVALID_REQUEST", "roomId in path and body must match")

    room = rooms_repository.get_by_id(db, room_id)
    if room is None:
        raise AppError(404, "ROOM_NOT_FOUND", "room not found")

    existing_schedule = schedules_repository.get_by_room_id(db, room_id)
    if existing_schedule is not None:
        raise AppError(409, "SCHEDULE_EXISTS", "schedule for this room already exists and cannot be changed")

    days_of_week = normalize_days_of_week(data.daysOfWeek)
    validate_time_range(data.startTime, data.endTime)

    schedule = schedules_repository.create_schedule(
        db=db,
        room_id=room_id,
        days_of_week=days_of_week,
        start_time=data.startTime,
        end_time=data.endTime,
    )
    db.commit()
    db.refresh(schedule)
    return schedule
