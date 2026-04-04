from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import rooms as rooms_repository
from app.repositories import schedules as schedules_repository


def validate_time_range(start_time, end_time) -> None:
    if end_time <= start_time:
        raise AppError(400, "INVALID_REQUEST", "endTime must be greater than startTime")


def normalize_intervals(intervals) -> list[dict]:
    if not intervals:
        raise AppError(400, "INVALID_REQUEST", "intervals cannot be empty")

    normalized_intervals = []

    for interval in intervals:
        validate_time_range(interval.startTime, interval.endTime)
        normalized_intervals.append(
            {
                "startTime": interval.startTime,
                "endTime": interval.endTime,
            }
        )

    normalized_intervals.sort(key=lambda item: item["startTime"])

    previous_interval = None
    for interval in normalized_intervals:
        if previous_interval is not None and interval["startTime"] < previous_interval["endTime"]:
            raise AppError(400, "INVALID_REQUEST", "intervals inside one day must not overlap")
        previous_interval = interval

    return normalized_intervals


def normalize_days(days) -> list[dict]:
    if not days:
        raise AppError(400, "INVALID_REQUEST", "days cannot be empty")

    normalized_days = []
    seen_days = set()

    for day in days:
        if day.dayOfWeek < 1 or day.dayOfWeek > 7:
            raise AppError(400, "INVALID_REQUEST", "dayOfWeek must contain values from 1 to 7")

        if day.dayOfWeek in seen_days:
            raise AppError(400, "INVALID_REQUEST", "dayOfWeek must not be duplicated")

        seen_days.add(day.dayOfWeek)
        normalized_days.append(
            {
                "dayOfWeek": day.dayOfWeek,
                "intervals": normalize_intervals(day.intervals),
            }
        )

    normalized_days.sort(key=lambda item: item["dayOfWeek"])
    return normalized_days


def build_legacy_schedule_values(normalized_days: list[dict]):
    days_of_week = []
    start_times = []
    end_times = []

    for day in normalized_days:
        days_of_week.append(day["dayOfWeek"])
        for interval in day["intervals"]:
            start_times.append(interval["startTime"])
            end_times.append(interval["endTime"])

    return days_of_week, min(start_times), max(end_times)


def create_schedule(db: Session, room_id, data):
    if data.roomId != room_id:
        raise AppError(400, "INVALID_REQUEST", "roomId in path and body must match")

    room = rooms_repository.get_by_id(db, room_id)
    if room is None:
        raise AppError(404, "ROOM_NOT_FOUND", "room not found")

    existing_schedule = schedules_repository.get_by_room_id(db, room_id)
    if existing_schedule is not None:
        raise AppError(409, "SCHEDULE_EXISTS", "schedule for this room already exists and cannot be changed")

    normalized_days = normalize_days(data.days)
    days_of_week, start_time, end_time = build_legacy_schedule_values(normalized_days)

    schedule = schedules_repository.create_schedule(
        db=db,
        room_id=room_id,
        days_of_week=days_of_week,
        start_time=start_time,
        end_time=end_time,
    )
    schedules_repository.create_intervals(db, schedule.id, normalized_days)

    db.commit()
    db.refresh(schedule)

    schedule_intervals = schedules_repository.list_intervals_by_schedule_id(db, schedule.id)
    return schedule, schedule_intervals
