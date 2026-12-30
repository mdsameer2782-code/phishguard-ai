import os
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader


prediction_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)


def require_api_key(
    key: str | None = Security(prediction_header),
):
    expected = os.getenv("PREDICTION_API_KEY")

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="API authentication not configured",
        )

    if not key or not secrets.compare_digest(
        key, expected
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid API credentials",
        )

    return key
