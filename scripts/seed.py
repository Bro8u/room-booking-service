import sys
import uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import models, schemas
from app.db import SessionLocal, create_db_and_tables
from app.repositories import schedules as schedules_repository
from app.repositories import slots as slots_repository
from app.security import hash_password
from app.services import schedules as schedules_service
from app.services import slots as slots_service
from app.utils import utc_now


ADMIN_ID = uuid.UUID("10000000-0000-0000-0000-000000000001")
USER_ID = uuid.UUID("10000000-0000-0000-0000-000000000002")

ROOM_BLUE_ID = uuid.UUID("20000000-0000-0000-0000-000000000001")
ROOM_GREEN_ID = uuid.UUID("20000000-0000-0000-0000-000000000002")
ROOM_ORANGE_ID = uuid.UUID("20000000-0000-0000-0000-000000000003")

ADMIN_EMAIL = "admin.seed@example.com"
USER_EMAIL = "user.seed@example.com"

ADMIN_PASSWORD = "admin123"
USER_PASSWORD = "user123"


def create_or_update_user(db, user_id, email: str, role: str, password: str):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        user = db.query(models.User).filter(models.User.email == email).first()

    password_hash, password_salt = hash_password(password)

    if user is None:
        user = models.User(
            id=user_id,
            email=email,
            role=role,
            password_hash=password_hash,
            password_salt=password_salt,
        )
        db.add(user)
    else:
        user.email = email
        user.role = role
        user.password_hash = password_hash
        user.password_salt = password_salt

    return user


def create_or_update_room(db, room_id, name: str, description: str, capacity: int):
    room = db.query(models.Room).filter(models.Room.id == room_id).first()

    if room is None:
        room = models.Room(
            id=room_id,
            name=name,
            description=description,
            capacity=capacity,
        )
        db.add(room)
    else:
        room.name = name
        room.description = description
        room.capacity = capacity

    return room


def ensure_schedule(db, room_id, tomorrow, day_after_tomorrow):
    existing_schedule = schedules_repository.get_by_room_id(db, room_id)
    if existing_schedule is not None:
        return existing_schedule

    data = schemas.ScheduleCreateRequest(
        roomId=room_id,
        days=[
            schemas.ScheduleDayRequest(
                dayOfWeek=tomorrow.isoweekday(),
                intervals=[
                    schemas.ScheduleIntervalRequest(startTime=time(9, 0), endTime=time(12, 0)),
                    schemas.ScheduleIntervalRequest(startTime=time(14, 0), endTime=time(17, 0)),
                ],
            ),
            schemas.ScheduleDayRequest(
                dayOfWeek=day_after_tomorrow.isoweekday(),
                intervals=[
                    schemas.ScheduleIntervalRequest(startTime=time(10, 0), endTime=time(13, 0)),
                ],
            ),
        ],
    )
    schedule, _ = schedules_service.create_schedule(db, room_id, data)
    return schedule


def list_all_slots_for_date(db, room_id, target_date):
    slots_service.list_available_slots(db, room_id, target_date)
    range_start = datetime.combine(target_date, datetime.min.time(), tzinfo=timezone.utc)
    range_end = range_start + timedelta(days=1)
    return slots_repository.list_by_room_and_range(db, room_id, range_start, range_end)


def ensure_booking(db, slot_id, user_id, status: str):
    booking_query = db.query(models.Booking).filter(models.Booking.slot_id == slot_id)

    if status == "active":
        booking = booking_query.filter(models.Booking.status == "active").first()
    else:
        booking = (
            booking_query
            .filter(models.Booking.user_id == user_id)
            .filter(models.Booking.status == status)
            .first()
        )

    if booking is not None:
        return booking

    booking = models.Booking(
        slot_id=slot_id,
        user_id=user_id,
        status=status,
        conference_link=None,
    )
    db.add(booking)
    return booking


def main():
    create_db_and_tables()

    db = SessionLocal()
    try:
        admin = create_or_update_user(db, ADMIN_ID, ADMIN_EMAIL, "admin", ADMIN_PASSWORD)
        user = create_or_update_user(db, USER_ID, USER_EMAIL, "user", USER_PASSWORD)

        blue_room = create_or_update_room(db, ROOM_BLUE_ID, "Blue room", "Seeded meeting room", 8)
        green_room = create_or_update_room(db, ROOM_GREEN_ID, "Green room", "Seeded meeting room", 6)
        orange_room = create_or_update_room(db, ROOM_ORANGE_ID, "Orange room", "Seeded meeting room", 12)
        db.commit()

        tomorrow = (utc_now() + timedelta(days=1)).date()
        day_after_tomorrow = (utc_now() + timedelta(days=2)).date()

        ensure_schedule(db, blue_room.id, tomorrow, day_after_tomorrow)
        ensure_schedule(db, green_room.id, tomorrow, day_after_tomorrow)
        ensure_schedule(db, orange_room.id, tomorrow, day_after_tomorrow)

        blue_slots = list_all_slots_for_date(db, blue_room.id, tomorrow)
        green_slots = list_all_slots_for_date(db, green_room.id, tomorrow)

        if blue_slots:
            ensure_booking(db, blue_slots[0].id, user.id, "active")
        if len(green_slots) > 1:
            ensure_booking(db, green_slots[1].id, user.id, "cancelled")

        db.commit()

        print("Seed completed.")
        print(f"Admin login: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
        print(f"User login: {USER_EMAIL} / {USER_PASSWORD}")
        print(f"Target date for slots: {tomorrow.isoformat()}")
        print(f"Blue room id: {blue_room.id}")
        print(f"Green room id: {green_room.id}")
        print(f"Orange room id: {orange_room.id}")
        print(f"Users created at: {admin.created_at.isoformat()} and {user.created_at.isoformat()}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
