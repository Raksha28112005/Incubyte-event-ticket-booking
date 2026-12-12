"""FastAPI application entry point for the Event Ticket Booking System."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine, get_db
from app.routers import auth, bookings, events


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Initialize database tables on application startup when using the primary DB."""
    if get_db not in application.dependency_overrides:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Event Ticket Booking System",
    description="REST API for managing events, bookings, and user authentication.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}
