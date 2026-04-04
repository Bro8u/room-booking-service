from sqlalchemy.orm import Session

from app import models


def get_by_room_id(db: Session, room_id):
    return db.query(models.Schedule).filter(models.Schedule.room_id == room_id).first()


def create_schedule(db: Session, room_id, days_of_week: list[int], start_time, end_time):
    schedule = models.Schedule(
        room_id=room_id,
        days_of_week=days_of_week,
        start_time=start_time,
        end_time=end_time,
    )
    db.add(schedule)
    return schedule
