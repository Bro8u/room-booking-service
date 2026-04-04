from datetime import date, datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.repositories import bookings as bookings_repository
from app.repositories import rooms as rooms_repository
from app.repositories import schedules as schedules_repository
from app.repositories import slots as slots_repository
from app.utils import build_utc_datetime


SLOT_DURATION_MINUTES = 30


def generate_slot_pairs_for_date(target_date: date, schedule) -> list[tuple[datetime, datetime]]:
    if target_date.isoweekday() not in schedule.days_of_week:
        return []

    pairs = []
    current_start = build_utc_datetime(target_date, schedule.start_time)
    day_end = build_utc_datetime(target_date, schedule.end_time)
    step = timedelta(minutes=SLOT_DURATION_MINUTES)

    while current_start + step <= day_end:
        current_end = current_start + step
        pairs.append((current_start, current_end))
        current_start = current_end

    return pairs


def list_available_slots(db: Session, room_id, target_date: date):
    room = rooms_repository.get_by_id(db, room_id)
    if room is None:
        raise AppError(404, "ROOM_NOT_FOUND", "room not found")

    schedule = schedules_repository.get_by_room_id(db, room_id)
    if schedule is None:
        return []

    range_start = datetime.combine(target_date, datetime.min.time(), tzinfo=timezone.utc)
    range_end = range_start + timedelta(days=1)

    slots = slots_repository.list_by_room_and_range(db, room_id, range_start, range_end)

    if not slots:
        slot_pairs = generate_slot_pairs_for_date(target_date, schedule)
        if slot_pairs:
            try:
                slots_repository.create_many(db, room_id, slot_pairs)
                db.commit()
            except IntegrityError:
                db.rollback()

            slots = slots_repository.list_by_room_and_range(db, room_id, range_start, range_end)

    if not slots:
        return []

    slot_ids = [slot.id for slot in slots]
    active_slot_ids = bookings_repository.list_active_slot_ids(db, slot_ids)

    free_slots = []
    for slot in slots:
        if slot.id not in active_slot_ids:
            free_slots.append(slot)

    return free_slots
