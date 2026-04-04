from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.schemas import RoomCreateRequest, RoomCreateResponse, RoomsListResponse, to_room_response
from app.services import rooms as rooms_service


router = APIRouter(tags=["Rooms"])


@router.get("/rooms/list", response_model=RoomsListResponse)
def list_rooms(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rooms = rooms_service.list_rooms(db)
    return RoomsListResponse(rooms=[to_room_response(room) for room in rooms])


@router.post("/rooms/create", response_model=RoomCreateResponse, status_code=status.HTTP_201_CREATED)
def create_room(
    data: RoomCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user["role"] != "admin":
        from app.errors import AppError

        raise AppError(403, "FORBIDDEN", "only admin can create rooms")

    room = rooms_service.create_room(db, data)
    return RoomCreateResponse(room=to_room_response(room))
