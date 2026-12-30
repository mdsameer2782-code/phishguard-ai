import json

import pytest
from redis.exceptions import ConnectionError

from backend.app.services import cache_service


class FakeRedis:
    def __init__(self):
        self.storage = {}
        self.ttl = None

    def get(self, key):
        return self.storage.get(key)

    def setex(self, key, ttl, value):
        self.ttl = ttl
        self.storage[key] = value
        return True

    def delete(self, key):
        return int(
            self.storage.pop(key, None) is not None
        )

    def ping(self):
        return True


@pytest.fixture
def client(monkeypatch):
    fake = FakeRedis()

    monkeypatch.setattr(
        cache_service,
        "get_redis_client",
        lambda: fake,
    )

    return fake


def test_cache_key_deterministic():
    assert cache_service.build_cache_key(
        "https://example.com", "0.2.0"
    ) == cache_service.build_cache_key(
        "https://example.com", "0.2.0"
    )


def test_cache_key_url_isolation():
    assert cache_service.build_cache_key(
        "https://example.com/a", "0.2.0"
    ) != cache_service.build_cache_key(
        "https://example.com/b", "0.2.0"
    )


def test_model_version_isolation():
    assert cache_service.build_cache_key(
        "https://example.com", "0.1.0"
    ) != cache_service.build_cache_key(
        "https://example.com", "0.2.0"
    )


def test_cache_miss(client):
    assert cache_service.get_cached_prediction(
        "https://example.com", "0.2.0"
    ) is None


def test_cache_hit(client):
    url = "https://example.com"

    assert cache_service.cache_prediction(
        url,
        "0.2.0",
        {
            "url": url,
            "verdict": "benign",
            "phishing_score": 0.01,
            "reasons": ["Test reason"],
        },
    )

    result = cache_service.get_cached_prediction(
        url, "0.2.0"
    )

    assert result["cache_hit"] is True
    assert result["verdict"] == "benign"
    assert result["url"] == url


def test_cache_ttl(client, monkeypatch):
    monkeypatch.setenv(
        "CACHE_TTL_SECONDS", "3600"
    )

    cache_service.cache_prediction(
        "https://example.com",
        "0.2.0",
        {"verdict": "benign"},
    )

    assert client.ttl == 3600


def test_raw_url_not_stored(client):
    url = "https://example.com?token=private"

    cache_service.cache_prediction(
        url,
        "0.2.0",
        {"url": url, "verdict": "benign"},
    )

    key, value = next(iter(client.storage.items()))

    assert url not in key
    assert "url" not in json.loads(value)
    assert "token=private" not in value


def test_cache_invalidation(client):
    url = "https://example.com"

    cache_service.cache_prediction(
        url,
        "0.2.0",
        {"verdict": "benign"},
    )

    assert cache_service.invalidate_prediction(
        url, "0.2.0"
    )

    assert cache_service.get_cached_prediction(
        url, "0.2.0"
    ) is None


def test_redis_failure(monkeypatch):
    def unavailable():
        raise ConnectionError("Redis unavailable")

    monkeypatch.setattr(
        cache_service,
        "get_redis_client",
        unavailable,
    )

    assert cache_service.get_cached_prediction(
        "https://example.com", "0.2.0"
    ) is None

    assert not cache_service.cache_prediction(
        "https://example.com",
        "0.2.0",
        {"verdict": "benign"},
    )

    assert not cache_service.cache_available()
