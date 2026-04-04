import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.schemas import SlotsListResponse, to_slot_response
from app.services import slots as slots_service


router = APIRouter(tags=["Slots"])


@router.get("/rooms/{roomId}/slots/list", response_model=SlotsListResponse)
def list_slots(
    roomId: uuid.UUID,
    date: date,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slots = slots_service.list_available_slots(db, roomId, date)
    return SlotsListResponse(slots=[to_slot_response(slot) for slot in slots])
