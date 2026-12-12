"""Event management API endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.models import User
from app.schemas import AddSeatsRequest, EventCreate, EventResponse, EventUpdate
from app.services.event_service import (
    DuplicateEventCodeError,
    EventHasBookingsError,
    EventNotFoundError,
    InvalidSearchRangeError,
    add_event_seats,
    create_event,
    delete_event,
    get_event_by_id,
    list_upcoming_events,
    update_event,
)

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> EventResponse:
    """Create a new event (admin only)."""
    try:
        event = create_event(db, event_data)
    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return EventResponse.model_validate(event)


@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def get_upcoming_events(
    search: str | None = Query(
        default=None, description="Search event name and description"
    ),
    category: str | None = Query(default=None, description="Filter by event category"),
    location: str | None = Query(
        default=None, description="Filter by event location or venue"
    ),
    event_date: date | None = Query(
        default=None, alias="date", description="Filter by UTC date (YYYY-MM-DD)"
    ),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[EventResponse]:
    """List and optionally filter upcoming events for authenticated users."""
    events = list_upcoming_events(
        db,
        search=search,
        category=category,
        location=location,
        event_date=event_date,
    )
    return [EventResponse.model_validate(event) for event in events]


@router.get(
    "/search",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def search_events(
    name: str | None = Query(default=None, description="Search by event name"),
    venue: str | None = Query(default=None, description="Search by venue/location"),
    search: str | None = Query(
        default=None, description="Search event name and description"
    ),
    category: str | None = Query(default=None, description="Filter by event category"),
    start_date: date | None = Query(
        default=None, description="Filter events on or after UTC date (YYYY-MM-DD)"
    ),
    end_date: date | None = Query(
        default=None, description="Filter events on or before UTC date (YYYY-MM-DD)"
    ),
    min_price: float | None = Query(
        default=None, ge=0, description="Minimum ticket price"
    ),
    max_price: float | None = Query(
        default=None, ge=0, description="Maximum ticket price"
    ),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[EventResponse]:
    """Search upcoming events by name, venue, category, date range, and price range."""
    try:
        events = list_upcoming_events(
            db,
            search=search,
            name=name,
            venue=venue,
            category=category,
            start_date=start_date,
            end_date=end_date,
            min_price=min_price,
            max_price=max_price,
        )
    except InvalidSearchRangeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return [EventResponse.model_validate(event) for event in events]


@router.get(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def get_event_details(
    event_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> EventResponse:
    """Retrieve a single event by ID for authenticated users."""
    try:
        event = get_event_by_id(db, event_id)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return EventResponse.model_validate(event)


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def modify_event(
    event_id: int,
    event_data: EventUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> EventResponse:
    """Update an existing event's details (admin only)."""
    try:
        event = update_event(db, event_id, event_data)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return EventResponse.model_validate(event)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_200_OK,
)
def remove_event(
    event_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict[str, str]:
    """Delete an unbooked event (admin only)."""
    try:
        delete_event(db, event_id)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventHasBookingsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return {"message": "Event deleted successfully."}


@router.post(
    "/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def add_seats_to_event(
    event_id: int,
    payload: AddSeatsRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> EventResponse:
    """Increase an event's available seats by a positive integer (admin only)."""
    try:
        event = add_event_seats(db, event_id, payload.seats)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return EventResponse.model_validate(event)
