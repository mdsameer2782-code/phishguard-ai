import pytest

from backend.app.services.explanation_service import (
    explain_prediction,
)

from backend.app.services.reason_formatter import (
    format_reason,
)


def test_positive_contribution():
    reason = format_reason("url_length", 120, 0.15)
    assert "increased" in reason


def test_negative_contribution():
    reason = format_reason("is_https", 1, -0.12)
    assert "uses HTTPS" in reason
    assert "reduced" in reason


def test_zero_contribution():
    reason = format_reason("url_length", 20, 0)
    assert "no measurable effect" in reason


@pytest.mark.parametrize("url", [
    "https://example.com",
    "http://secure-login-123.example:8080/verify/account",
])
def test_model_explanation(url):
    result = explain_prediction(url)

    assert result["model_version"] == "0.2.0"
    assert result["decision_source"] == "model"
    assert result["explanation_method"] == "SHAP TreeExplainer"

    assert result["verdict"] in {"benign", "phishing"}
    assert 0 <= result["phishing_score"] <= 1

    assert len(result["reasons"]) >= 2
    assert len(result["reasons"]) == len(
        result["feature_contributions"]
    )

    for reason, detail in zip(
        result["reasons"],
        result["feature_contributions"],
    ):
        assert reason == detail["reason"]
        assert abs(detail["contribution"]) > 0

        if detail["contribution"] > 0:
            assert "increased" in reason
        else:
            assert "reduced" in reason


def test_invalid_url():
    with pytest.raises(ValueError):
        explain_prediction("invalid-url")
