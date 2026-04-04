import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.errors import AppError
from app.schemas import ScheduleCreateRequest, ScheduleCreateResponse, to_schedule_response
from app.services import schedules as schedules_service


router = APIRouter(tags=["Schedules"])


@router.post(
    "/rooms/{roomId}/schedule/create",
    response_model=ScheduleCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule(
    roomId: uuid.UUID,
    data: ScheduleCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user["role"] != "admin":
        raise AppError(403, "FORBIDDEN", "only admin can create schedules")

    schedule, schedule_intervals = schedules_service.create_schedule(db, roomId, data)
    return ScheduleCreateResponse(schedule=to_schedule_response(schedule, schedule_intervals))
