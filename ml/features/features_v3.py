from ml.features.advanced_features import (
    extract_advanced_features,
)

from ml.features.brand_features import (
    extract_brand_features,
)


def extract_v3_features(url):
    features = extract_advanced_features(url)

    features.update(
        extract_brand_features(url)
    )

    return features
