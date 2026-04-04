import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.schemas import (
    BookingCreateRequest,
    BookingCreateResponse,
    BookingResponse,
    BookingsListResponse,
    BookingsMyResponse,
    PaginationResponse,
    to_booking_response,
)
from app.services import bookings as bookings_service


router = APIRouter(tags=["Bookings"])


@router.post("/bookings/create", response_model=BookingCreateResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = bookings_service.create_booking(db, data, current_user)
    return BookingCreateResponse(booking=to_booking_response(booking))


@router.get("/bookings/list", response_model=BookingsListResponse)
def list_all_bookings(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookings, total = bookings_service.list_all_bookings(db, current_user, page, pageSize)
    return BookingsListResponse(
        bookings=[to_booking_response(booking) for booking in bookings],
        pagination=PaginationResponse(page=page, pageSize=pageSize, total=total),
    )


@router.get("/bookings/my", response_model=BookingsMyResponse)
def list_my_bookings(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bookings = bookings_service.list_my_bookings(db, current_user)
    return BookingsMyResponse(bookings=[to_booking_response(booking) for booking in bookings])


@router.post("/bookings/{bookingId}/cancel", response_model=BookingCreateResponse)
def cancel_booking(
    bookingId: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = bookings_service.cancel_booking(db, bookingId, current_user)
    return BookingCreateResponse(booking=to_booking_response(booking))
