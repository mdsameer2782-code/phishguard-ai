from unittest.mock import patch

import pytest

from fastapi import HTTPException
from redis.exceptions import RedisError

from backend.app.core.rate_limit import (
    enforce_rate_limit,
)


TARGET = (
    "backend.app.core.rate_limit.get_redis_client"
)


def test_request_allowed():
    with patch(TARGET) as client:
        client.return_value.eval.return_value = [1, 60]

        enforce_rate_limit("test-key", "prediction", 120)


def test_request_at_limit():
    with patch(TARGET) as client:
        client.return_value.eval.return_value = [120, 30]

        enforce_rate_limit("test-key", "prediction", 120)


def test_request_above_limit():
    with patch(TARGET) as client:
        client.return_value.eval.return_value = [121, 25]

        with pytest.raises(HTTPException) as error:
            enforce_rate_limit(
                "test-key", "prediction", 120
            )

        assert error.value.status_code == 429
        assert error.value.headers["Retry-After"] == "25"


def test_redis_unavailable():
    with patch(TARGET) as client:
        client.return_value.eval.side_effect = RedisError()

        with pytest.raises(HTTPException) as error:
            enforce_rate_limit(
                "test-key", "prediction", 120
            )

        assert error.value.status_code == 503


def test_key_not_stored_in_plain_text():
    with patch(TARGET) as client:
        client.return_value.eval.return_value = [1, 60]

        enforce_rate_limit(
            "secret-test-key", "prediction", 120
        )

        args = client.return_value.eval.call_args.args

        assert "secret-test-key" not in args[2]


def test_separate_rate_limit_scopes():
    with patch(TARGET) as client:
        client.return_value.eval.return_value = [1, 60]

        enforce_rate_limit("key", "prediction", 120)

        first = client.return_value.eval.call_args.args[2]

        enforce_rate_limit("key", "reports", 10)

        second = client.return_value.eval.call_args.args[2]

        assert first != second
