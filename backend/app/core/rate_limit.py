import hashlib
import os

from fastapi import Depends, HTTPException
from redis.exceptions import RedisError

from backend.app.core.api_auth import require_api_key

from backend.app.services.cache_service import (
    get_redis_client,
)


RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

local ttl = redis.call('TTL', KEYS[1])

return {count, ttl}
"""


def enforce_rate_limit(
    api_key,
    scope,
    limit,
    window=60,
):
    digest = hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()

    redis_key = (
        f"phishguard:rate:v1:{scope}:{digest}"
    )

    try:
        count, ttl = get_redis_client().eval(
            RATE_LIMIT_SCRIPT,
            1,
            redis_key,
            window,
        )

    except RedisError:
        raise HTTPException(
            status_code=503,
            detail="Rate limiting service unavailable",
        )

    if int(count) > limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={
                "Retry-After": str(max(1, int(ttl)))
            },
        )


def limit_predictions(
    key: str = Depends(require_api_key),
):
    enforce_rate_limit(
        api_key=key,
        scope="prediction",
        limit=max(
            1,
            int(os.getenv(
                "PREDICTION_RATE_LIMIT", "120"
            )),
        ),
    )


def limit_reports(
    key: str = Depends(require_api_key),
):
    enforce_rate_limit(
        api_key=key,
        scope="reports",
        limit=max(
            1,
            int(os.getenv(
                "REPORT_RATE_LIMIT", "10"
            )),
        ),
    )
