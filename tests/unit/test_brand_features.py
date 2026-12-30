from ml.features.brand_features import (
    extract_brand_features,
)

from ml.features.features_v3 import (
    extract_v3_features,
)


def test_feature_count():
    features = extract_v3_features(
        "https://www.google.com/search?q=python"
    )

    assert len(features) == 47


def test_official_google():
    features = extract_brand_features(
        "https://www.google.com"
    )

    assert features["official_brand_domain"] == 1
    assert features["brand_lookalike_flag"] == 0


def test_misspelled_google():
    features = extract_brand_features(
        "https://gooogle.example"
    )

    assert features["brand_lookalike_flag"] == 1
    assert features["official_brand_domain"] == 0


def test_brand_impersonation():
    features = extract_brand_features(
        "https://paypal-security.example"
    )

    assert features["brand_embedded_flag"] == 1
    assert features["official_brand_domain"] == 0


def test_unrelated_domain():
    features = extract_brand_features(
        "https://example.com"
    )

    assert features["brand_lookalike_flag"] == 0
    assert features["official_brand_domain"] == 0


def test_fake_brand_subdomain():
    features = extract_brand_features(
        "https://google.example.com"
    )

    assert features["official_brand_domain"] == 0


def test_brand_similarity_range():
    features = extract_brand_features(
        "https://paypa1.example"
    )

    assert 0 <= features["brand_max_similarity"] <= 1


def test_ip_hostname():
    features = extract_brand_features(
        "http://192.0.2.1/login"
    )

    assert features["official_brand_domain"] == 0
