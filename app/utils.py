from datetime import date, datetime, time, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_utc_datetime(day: date, value: time) -> datetime:
    return datetime.combine(day, value, tzinfo=timezone.utc)


def is_30_minute_aligned(value: time) -> bool:
    return value.second == 0 and value.microsecond == 0 and value.minute in (0, 30)
