import hashlib
import json
import logging
import os

from functools import lru_cache

import redis
from redis.exceptions import RedisError
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

CACHE_NAMESPACE = "phishguard:prediction:v1"


@lru_cache(maxsize=1)
def get_redis_client():
    return redis.Redis.from_url(
        os.getenv(
            "REDIS_URL",
            "redis://localhost:6379/0",
        ),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )


def build_cache_key(url, model_version):
    digest = hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()

    return (
        f"{CACHE_NAMESPACE}:"
        f"{model_version}:{digest}"
    )


def get_cached_prediction(url, model_version):
    key = build_cache_key(url, model_version)

    try:
        value = get_redis_client().get(key)

        if value is None:
            return None

        result = json.loads(value)

        if not isinstance(result, dict):
            return None

        result["url"] = url
        result["cache_hit"] = True

        return result

    except (RedisError, ValueError):
        logger.warning("Prediction cache read failed")
        return None


def cache_prediction(url, model_version, prediction):
    key = build_cache_key(url, model_version)

    payload = {
        field: value
        for field, value in prediction.items()
        if field not in {"url", "cache_hit"}
    }

    try:
        ttl = max(
            1,
            int(os.getenv("CACHE_TTL_SECONDS", "3600")),
        )

        get_redis_client().setex(
            key,
            ttl,
            json.dumps(payload, allow_nan=False),
        )

        return True

    except (RedisError, ValueError, TypeError):
        logger.warning("Prediction cache write failed")
        return False


def invalidate_prediction(url, model_version):
    key = build_cache_key(url, model_version)

    try:
        return bool(get_redis_client().delete(key))

    except RedisError:
        logger.warning("Prediction cache invalidation failed")
        return False


def cache_available():
    try:
        return bool(get_redis_client().ping())

    except RedisError:
        return False
