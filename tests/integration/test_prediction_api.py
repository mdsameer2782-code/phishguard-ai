from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import prediction_service

client = TestClient(app, headers={"X-API-Key": __import__("os").environ["PREDICTION_API_KEY"]})


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["model_available"] is True
    assert response.json()["version"] == "0.5.0"


def test_allowlist_override():
    response = client.post(
        "/api/v1/predict",
        json={"url": "https://example.com/login"},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["verdict"] == "benign"
    assert result["decision_source"] == "allowlist"
    assert result["phishing_score"] is None
    assert result["cache_hit"] is False
    assert len(result["reasons"]) >= 2


def test_blocklist_override():
    response = client.post(
        "/api/v1/predict",
        json={"url": "https://blocked-phishing.example"},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["verdict"] == "phishing"
    assert result["decision_source"] == "blocklist"
    assert result["phishing_score"] is None
    assert len(result["reasons"]) >= 2


def test_allowlist_bypasses_model_and_cache():
    with patch.object(
        prediction_service, "load_artifact"
    ) as model, patch.object(
        prediction_service, "get_cached_prediction"
    ) as cache:

        result = prediction_service.predict_url(
            "https://example.com/login"
        )

        assert result["verdict"] == "benign"
        model.assert_not_called()
        cache.assert_not_called()


def test_blocklist_bypasses_model_and_cache():
    with patch.object(
        prediction_service, "load_artifact"
    ) as model, patch.object(
        prediction_service, "get_cached_prediction"
    ) as cache:

        result = prediction_service.predict_url(
            "https://blocked-phishing.example"
        )

        assert result["verdict"] == "phishing"
        model.assert_not_called()
        cache.assert_not_called()


def test_model_prediction(monkeypatch):
    monkeypatch.setattr(
        prediction_service,
        "get_cached_prediction",
        lambda *args: None,
    )

    monkeypatch.setattr(
        prediction_service,
        "cache_prediction",
        lambda *args: True,
    )

    response = client.post(
        "/api/v1/predict",
        json={
            "url": "http://secure-login-123.example:8080/verify/account"
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["decision_source"] == "model"
    assert result["model_version"] == "0.2.0"
    assert 0 <= result["phishing_score"] <= 1
    assert len(result["reasons"]) >= 2
    assert result["cache_hit"] is False
    assert result["explanation_method"] == "SHAP TreeExplainer"

    expected = (
        "phishing"
        if result["phishing_score"] >= result["threshold"]
        else "benign"
    )

    assert result["verdict"] == expected


def test_cached_prediction_bypasses_inference(monkeypatch):
    url = "https://cache-test.example"

    cached = {
        "url": url,
        "verdict": "benign",
        "phishing_score": 0.01,
        "model_version": "0.2.0",
        "decision_source": "model",
        "cache_hit": True,
    }

    monkeypatch.setattr(
        prediction_service,
        "get_cached_prediction",
        lambda *args: cached,
    )

    with patch.object(
        prediction_service, "explain_prediction"
    ) as inference:

        result = prediction_service.predict_url(url)

        assert result["cache_hit"] is True
        inference.assert_not_called()


def test_cache_unavailable_does_not_block_prediction(monkeypatch):
    monkeypatch.setattr(
        prediction_service,
        "get_cached_prediction",
        lambda *args: None,
    )

    monkeypatch.setattr(
        prediction_service,
        "cache_prediction",
        lambda *args: False,
    )

    response = client.post(
        "/api/v1/predict",
        json={"url": "https://fallback-test.example"},
    )

    assert response.status_code == 200
    assert response.json()["decision_source"] == "model"


@pytest.mark.parametrize("url", [
    "",
    "invalid-url",
    "ftp://example.com",
    "javascript:alert(1)",
    "https://",
    "https://example.com@attacker.example",
    "https://example.com:99999",
    "https://example.com/a b",
])
def test_invalid_urls(url):
    response = client.post(
        "/api/v1/predict",
        json={"url": url},
    )

    assert response.status_code == 422


def test_missing_url():
    response = client.post(
        "/api/v1/predict",
        json={},
    )

    assert response.status_code == 422


def test_excessive_url_length():
    response = client.post(
        "/api/v1/predict",
        json={"url": "https://example.com/" + "a" * 8192},
    )

    assert response.status_code == 422


