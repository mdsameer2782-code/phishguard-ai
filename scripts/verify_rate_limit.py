import uuid

from fastapi import HTTPException

from backend.app.core.rate_limit import enforce_rate_limit
from backend.app.services.cache_service import get_redis_client

assert get_redis_client().ping()
print("Redis connection: PASSED")

key = "test-" + uuid.uuid4().hex

for i in range(1, 5):
    try:
        enforce_rate_limit(
            api_key=key,
            scope="integration-test",
            limit=3,
            window=60,
        )

        assert i <= 3
        print(f"Request {i}: ALLOWED")

    except HTTPException as exc:
        assert i == 4
        assert exc.status_code == 429
        print(f"Request {i}: BLOCKED (HTTP 429)")

print("Live Redis rate limiting: PASSED")
