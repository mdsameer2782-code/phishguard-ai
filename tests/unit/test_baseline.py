import pytest

from fastapi.testclient import TestClient
from backend.app.main import app
from ml.features.url_features import extract_features


client = TestClient(app, headers={"X-API-Key": __import__("os").environ["PREDICTION_API_KEY"]})


def test_feature_count():
    features = extract_features("https://regression-test.example")
    assert len(features) == 26


def test_https_feature():
    assert extract_features(
        "https://regression-test.example"
    )["is_https"] == 1


def test_invalid_url():
    with pytest.raises(ValueError):
        extract_features("invalid-url")


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_available"] is True


def test_prediction():
    response = client.post(
        "/api/v1/predict",
        json={"url": "https://regression-test.example"},
    )

    assert response.status_code == 200

    result = response.json()

    assert result["verdict"] in {"benign", "phishing"}
    assert 0 <= result["phishing_score"] <= 1


def test_invalid_prediction():
    response = client.post(
        "/api/v1/predict",
        json={"url": "invalid-url"},
    )

    assert response.status_code == 422


