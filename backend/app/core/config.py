"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

_DEV_FALLBACK_JWT_SECRET = "dev-insecure-secret-key-change-before-production"

APP_ENV: str = os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower()

JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", _DEV_FALLBACK_JWT_SECRET)
if APP_ENV == "production" and (
    not JWT_SECRET_KEY or JWT_SECRET_KEY == _DEV_FALLBACK_JWT_SECRET
):
    raise RuntimeError(
        "JWT_SECRET_KEY must be set to a strong secret in production."
    )

JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

_raw_cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
CORS_ORIGINS: list[str] = [
    origin.strip().rstrip("/")
    for origin in _raw_cors_origins.split(",")
    if origin.strip()
]
CORS_ORIGIN_REGEX: str | None = os.getenv("CORS_ORIGIN_REGEX") or None
