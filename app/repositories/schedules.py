from sqlalchemy.orm import Session

from app import models


def get_by_room_id(db: Session, room_id):
    return db.query(models.Schedule).filter(models.Schedule.room_id == room_id).first()


def list_intervals_by_schedule_id(db: Session, schedule_id):
    return (
        db.query(models.ScheduleInterval)
        .filter(models.ScheduleInterval.schedule_id == schedule_id)
        .order_by(models.ScheduleInterval.day_of_week.asc(), models.ScheduleInterval.start_time.asc())
        .all()
    )


def list_intervals_by_schedule_and_day(db: Session, schedule_id, day_of_week: int):
    return (
        db.query(models.ScheduleInterval)
        .filter(models.ScheduleInterval.schedule_id == schedule_id)
        .filter(models.ScheduleInterval.day_of_week == day_of_week)
        .order_by(models.ScheduleInterval.start_time.asc())
        .all()
    )


def create_schedule(db: Session, room_id, days_of_week: list[int], start_time, end_time):
    schedule = models.Schedule(
        room_id=room_id,
        days_of_week=days_of_week,
        start_time=start_time,
        end_time=end_time,
    )
    db.add(schedule)
    db.flush()
    return schedule


def create_intervals(db: Session, schedule_id, normalized_days: list[dict]):
    created_items = []

    for day in normalized_days:
        for interval in day["intervals"]:
            schedule_interval = models.ScheduleInterval(
                schedule_id=schedule_id,
                day_of_week=day["dayOfWeek"],
                start_time=interval["startTime"],
                end_time=interval["endTime"],
            )
            db.add(schedule_interval)
            created_items.append(schedule_interval)

    return created_items
