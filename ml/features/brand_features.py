import re
from functools import lru_cache
from urllib.parse import urlsplit

from rapidfuzz.distance import Levenshtein

from ml.features.url_features import extractor


BRAND_DOMAINS = {
    "google": {"google.com", "google.co.in"},
    "microsoft": {"microsoft.com"},
    "apple": {"apple.com"},
    "amazon": {"amazon.com", "amazon.in", "amazon.co.uk"},
    "paypal": {"paypal.com"},
    "facebook": {"facebook.com"},
    "instagram": {"instagram.com"},
    "netflix": {"netflix.com"},
    "linkedin": {"linkedin.com"},
    "github": {"github.com"},
    "dropbox": {"dropbox.com"},
    "outlook": {"outlook.com"},
    "yahoo": {"yahoo.com"},
    "whatsapp": {"whatsapp.com"},
    "adobe": {"adobe.com"},
    "openai": {"openai.com"},
}

CHARACTER_MAP = str.maketrans({
    "0": "o",
    "1": "l",
    "3": "e",
    "4": "a",
    "5": "s",
    "7": "t",
})


@lru_cache(maxsize=32768)
def analyze_hostname(host):
    domain = extractor(host)

    registered = (
        f"{domain.domain}.{domain.suffix}"
        if domain.suffix else host
    )

    if domain.suffix:
        label = domain.domain or host
    else:
        labels = host.split(".")
        label = labels[-2] if len(labels) >= 2 else host

    normalized = re.sub(
        r"[^a-z0-9]", "", label.lower()
    ).translate(CHARACTER_MAP)

    minimum_distance = min(
        Levenshtein.distance(normalized, brand)
        for brand in BRAND_DOMAINS
    )

    similarity = 0.0
    lookalike = 0
    embedded_brand = 0
    official_domain = 0

    for brand, official_domains in BRAND_DOMAINS.items():
        if registered in official_domains:
            official_domain = 1
            continue

        distance = Levenshtein.distance(
            normalized, brand
        )

        similarity = max(
            similarity,
            Levenshtein.normalized_similarity(
                normalized, brand
            ),
        )

        if distance <= 1:
            lookalike = 1

        if brand in normalized:
            embedded_brand = 1

    return (
        minimum_distance,
        similarity,
        lookalike,
        embedded_brand,
        official_domain,
    )


def extract_brand_features(url):
    host = (urlsplit(url).hostname or "").lower().rstrip(".")

    distance, similarity, lookalike, embedded, official = (
        analyze_hostname(host)
    )

    return {
        "brand_min_edit_distance": distance,
        "brand_max_similarity": similarity,
        "brand_lookalike_flag": lookalike,
        "brand_embedded_flag": embedded,
        "official_brand_domain": official,
    }

