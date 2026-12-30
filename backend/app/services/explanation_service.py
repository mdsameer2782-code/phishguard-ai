from backend.app.core.config import settings
from ml.features.features_v3 import extract_v3_features
from ml.features.url_features import extract_features
from backend.app.services.reason_formatter import format_reason
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap

from ml.features.advanced_features import (
    extract_advanced_features,
)

ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = ROOT / settings.model_path

FEATURE_NAMES = {
    "url_length": "URL length",
    "hostname_length": "hostname length",
    "path_length": "URL path length",
    "query_length": "query string length",
    "subdomain_count": "number of subdomains",
    "tld_length": "domain suffix length",
    "is_https": "HTTPS usage",
    "is_ip_address": "IP address usage",
    "digit_count": "number of digits",
    "digit_ratio": "proportion of digits",
    "letter_ratio": "proportion of letters",
    "dot_count": "number of dots",
    "hyphen_count": "number of hyphens",
    "at_count": "number of @ symbols",
    "slash_count": "number of slashes",
    "question_count": "number of question marks",
    "equals_count": "number of equals signs",
    "ampersand_count": "number of ampersands",
    "percent_count": "number of percent signs",
    "encoded_char_count": "encoded characters",
    "special_char_ratio": "special character ratio",
    "url_entropy": "URL character complexity",
    "hostname_entropy": "hostname character complexity",
    "has_punycode": "Punycode usage",
    "has_userinfo": "embedded user information",
    "path_depth": "URL path depth",
    "registered_domain_length": "registered domain length",
    "registered_domain_entropy": "registered domain complexity",
    "hostname_digit_ratio": "hostname digit ratio",
    "hostname_hyphen_count": "hostname hyphens",
    "max_hostname_label_length": "longest hostname segment",
    "suspicious_keyword_count": "security and account-related keywords",
    "query_parameter_count": "number of query parameters",
    "nonstandard_port": "nonstandard port usage",
    "has_explicit_port": "explicit port usage",
    "fragment_length": "URL fragment length",
    "max_repeated_character_length": "repeated characters",
    "hostname_label_count": "hostname segments",
    "path_entropy": "URL path complexity",
    "query_entropy": "query string complexity",
    "encoded_character_ratio": "encoded character ratio",
    "non_ascii_character_count": "non-ASCII characters",
}


@lru_cache(maxsize=1)
def load_artifact():
    return joblib.load(MODEL_PATH)


@lru_cache(maxsize=1)
def load_explainer():
    artifact = load_artifact()
    return shap.TreeExplainer(artifact["model"])


def format_value(value):
    value = float(value)

    if value.is_integer():
        return str(int(value))

    return f"{value:.4f}"


def build_reason(feature, value, contribution):
    name = FEATURE_NAMES.get(
        feature,
        feature.replace("_", " "),
    )

    direction = (
        "increased"
        if contribution > 0
        else "decreased"
    )

    return (
        f"The URL's {name} "
        f"(value: {format_value(value)}) "
        f"{direction} the model's phishing score."
    )


def explain_prediction(url, top_k=3):
    artifact = load_artifact()
    model = artifact["model"]
    feature_names = artifact["features"]

    pipelines = {
        "baseline": extract_features,
        "advanced": extract_advanced_features,
        "v3": extract_v3_features,
    }

    pipeline_name = artifact.get("feature_pipeline", "advanced")

    if pipeline_name not in pipelines:
        raise RuntimeError(
            f"Unsupported feature pipeline: {pipeline_name}"
        )

    features = pipelines[pipeline_name](url)

    missing = set(feature_names) - set(features)

    if missing:
        raise RuntimeError(
            f"Missing model features: {sorted(missing)}"
        )

    X = pd.DataFrame(
        [features],
        columns=feature_names,
    )

    class_index = list(model.classes_).index(1)

    score = float(
        model.predict_proba(X)[0, class_index]
    )

    threshold = float(artifact["threshold"])

    verdict = (
        "phishing"
        if score >= threshold
        else "benign"
    )

    explainer = load_explainer()

    raw_values = explainer.shap_values(X)

    if isinstance(raw_values, list):
        contributions = np.asarray(
            raw_values[class_index]
        )[0]
    else:
        values = np.asarray(raw_values)

        if values.ndim == 3:
            contributions = values[
                0, :, class_index
            ]
        else:
            raise RuntimeError(
                "Unexpected SHAP output shape: "
                f"{values.shape}"
            )

    expected_values = np.asarray(
        explainer.expected_value
    ).reshape(-1)

    base_value = float(
        expected_values[class_index]
    )

    reconstructed = (
        base_value + float(contributions.sum())
    )

    if not np.isclose(
        reconstructed,
        score,
        atol=1e-5,
        rtol=1e-5,
    ):
        raise RuntimeError(
            "SHAP contributions do not match "
            "the model prediction."
        )

    details = []

    for feature, contribution in zip(
        feature_names,
        contributions,
    ):
        contribution = float(contribution)

        if abs(contribution) <= 1e-8:
            continue

        details.append({
            "feature": feature,
            "value": float(features[feature]),
            "contribution": contribution,
            "direction": (
                "increases_risk"
                if contribution > 0
                else "decreases_risk"
            ),
            "reason": format_reason(
                feature,
                features[feature],
                contribution,
            ),
        })

    supporting = [
        item for item in details
        if (
            item["contribution"] > 0
            if verdict == "phishing"
            else item["contribution"] < 0
        )
    ]

    opposing = [
        item for item in details
        if item not in supporting
    ]

    supporting.sort(
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    opposing.sort(
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    selected = (supporting + opposing)[:top_k]

    return {
        "url": url,
        "verdict": verdict,
        "phishing_score": round(score, 6),
        "threshold": threshold,
        "model_version": artifact["version"],
        "decision_source": "model",
        "reasons": [
            item["reason"] for item in selected
        ],
        "feature_contributions": selected,
        "explanation_method": "SHAP TreeExplainer",
        "base_value": base_value,
    }

