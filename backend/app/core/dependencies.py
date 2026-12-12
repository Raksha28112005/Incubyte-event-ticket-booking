"""FastAPI dependencies for JWT authentication and role-based authorization."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized_exception(detail: str = "Could not validate credentials.") -> HTTPException:
    """Build a standard HTTP 401 exception with Bearer challenge header."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and return the authenticated user from a Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized_exception("Authentication required.")

    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise _unauthorized_exception(str(exc)) from exc

    subject = payload.get("sub")
    if subject is None:
        raise _unauthorized_exception()

    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise _unauthorized_exception() from exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise _unauthorized_exception()

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has admin privileges."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges are required for this operation.",
        )
    return current_user
