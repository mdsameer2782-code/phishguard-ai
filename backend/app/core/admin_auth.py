import os
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

admin_header = APIKeyHeader(
    name="X-Admin-Key",
    auto_error=False,
)


def require_admin(key: str | None = Security(admin_header)):
    expected = os.getenv("ADMIN_API_KEY")

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication not configured",
        )

    if not key or not secrets.compare_digest(key, expected):
        raise HTTPException(
            status_code=401,
            detail="Invalid admin credentials",
        )
