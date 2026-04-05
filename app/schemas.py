import uuid
from datetime import datetime, time
from typing import Optional

from pydantic import BaseModel, Field


class DummyLoginRequest(BaseModel):
    role: str


class AuthTokenResponse(BaseModel):
    token: str


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    createdAt: datetime


class RegisterResponse(BaseModel):
    user: UserResponse


class RoomCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    capacity: Optional[int] = None


class RoomResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    capacity: Optional[int] = None
    createdAt: datetime


class RoomsListResponse(BaseModel):
    rooms: list[RoomResponse]


class RoomCreateResponse(BaseModel):
    room: RoomResponse


class ScheduleIntervalRequest(BaseModel):
    startTime: time
    endTime: time


class ScheduleDayRequest(BaseModel):
    dayOfWeek: int
    intervals: list[ScheduleIntervalRequest]


class ScheduleCreateRequest(BaseModel):
    roomId: uuid.UUID
    days: list[ScheduleDayRequest]


class ScheduleIntervalResponse(BaseModel):
    startTime: str
    endTime: str


class ScheduleDayResponse(BaseModel):
    dayOfWeek: int
    intervals: list[ScheduleIntervalResponse]


class ScheduleResponse(BaseModel):
    id: uuid.UUID
    roomId: uuid.UUID
    days: list[ScheduleDayResponse]
    createdAt: datetime


class ScheduleCreateResponse(BaseModel):
    schedule: ScheduleResponse


class SlotResponse(BaseModel):
    id: uuid.UUID
    roomId: uuid.UUID
    start: datetime
    end: datetime
    createdAt: datetime


class SlotsListResponse(BaseModel):
    slots: list[SlotResponse]


class BookingCreateRequest(BaseModel):
    slotId: uuid.UUID
    createConferenceLink: bool = False


class BookingResponse(BaseModel):
    id: uuid.UUID
    slotId: uuid.UUID
    userId: uuid.UUID
    status: str
    conferenceLink: Optional[str] = None
    createdAt: datetime


class BookingCreateResponse(BaseModel):
    booking: BookingResponse


class BookingsMyResponse(BaseModel):
    bookings: list[BookingResponse]


class PaginationResponse(BaseModel):
    page: int
    pageSize: int
    total: int


class BookingsListResponse(BaseModel):
    bookings: list[BookingResponse]
    pagination: PaginationResponse


class InfoResponse(BaseModel):
    status: str


def to_room_response(room) -> RoomResponse:
    return RoomResponse(
        id=room.id,
        name=room.name,
        description=room.description,
        capacity=room.capacity,
        createdAt=room.created_at,
    )


def to_user_response(user) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        createdAt=user.created_at,
    )


def to_schedule_response(schedule, schedule_intervals) -> ScheduleResponse:
    grouped_days = []
    current_day = None

    for interval in schedule_intervals:
        if current_day is None or current_day["dayOfWeek"] != interval.day_of_week:
            current_day = {
                "dayOfWeek": interval.day_of_week,
                "intervals": [],
            }
            grouped_days.append(current_day)

        current_day["intervals"].append(
            ScheduleIntervalResponse(
                startTime=interval.start_time.isoformat(),
                endTime=interval.end_time.isoformat(),
            )
        )

    return ScheduleResponse(
        id=schedule.id,
        roomId=schedule.room_id,
        days=[
            ScheduleDayResponse(
                dayOfWeek=day["dayOfWeek"],
                intervals=day["intervals"],
            )
            for day in grouped_days
        ],
        createdAt=schedule.created_at,
    )


def to_slot_response(slot) -> SlotResponse:
    return SlotResponse(
        id=slot.id,
        roomId=slot.room_id,
        start=slot.start,
        end=slot.end,
        createdAt=slot.created_at,
    )


def to_booking_response(booking) -> BookingResponse:
    return BookingResponse(
        id=booking.id,
        slotId=booking.slot_id,
        userId=booking.user_id,
        status=booking.status,
        conferenceLink=booking.conference_link,
        createdAt=booking.created_at,
    )
