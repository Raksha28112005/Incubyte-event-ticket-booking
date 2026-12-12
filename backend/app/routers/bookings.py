"""Ticket booking and cancellation API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import BookingCreate, BookingResponse
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    BookingOwnershipError,
    CancellationWindowClosedError,
    InsufficientSeatsError,
    PastEventBookingError,
    book_tickets,
    cancel_booking,
    get_user_bookings,
)
from app.services.event_service import EventNotFoundError

router = APIRouter(tags=["Bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
@router.post(
    "/api/events/{event_id}/bookings",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def book_event_tickets(
    event_id: int,
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """Book one or more tickets for an upcoming event."""
    try:
        booking = book_tickets(db, current_user.id, event_id, booking_data.tickets)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (PastEventBookingError, InsufficientSeatsError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return BookingResponse.model_validate(booking)


@router.get(
    "/api/bookings/me",
    response_model=list[BookingResponse],
    status_code=status.HTTP_200_OK,
)
def view_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BookingResponse]:
    """Return all bookings owned by the currently authenticated user."""
    bookings = get_user_bookings(db, current_user.id)
    return [BookingResponse.model_validate(booking) for booking in bookings]


@router.post(
    "/api/bookings/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
@router.delete(
    "/api/bookings/{booking_id}",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def cancel_user_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """Cancel a confirmed booking owned by the authenticated user."""
    try:
        booking = cancel_booking(db, current_user.id, booking_id)
    except BookingNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except BookingOwnershipError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except (BookingAlreadyCancelledError, CancellationWindowClosedError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return BookingResponse.model_validate(booking)
