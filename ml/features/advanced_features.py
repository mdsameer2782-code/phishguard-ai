import re
from urllib.parse import urlsplit

from ml.features.url_features import (
    extract_features,
    entropy,
    extractor,
)


SUSPICIOUS_KEYWORDS = (
    "login",
    "signin",
    "verify",
    "verification",
    "secure",
    "account",
    "password",
    "update",
    "confirm",
    "wallet",
    "payment",
    "recover",
    "reset",
    "authenticate",
)


def extract_advanced_features(url):
    features = extract_features(url)

    parsed = urlsplit(url)
    host = parsed.hostname or ""
    host = host.lower().rstrip(".")

    domain = extractor(host)

    registered_domain = (
        f"{domain.domain}.{domain.suffix}"
        if domain.domain and domain.suffix
        else host
    )

    labels = [
        label for label in host.split(".")
        if label
    ]

    text = (
        host + parsed.path + "?" + parsed.query
    ).lower()

    port = parsed.port

    repeated = re.findall(r"(.)\1*", url)

    max_repeat = max(
        (
            len(match.group(0))
            for match in re.finditer(r"(.)\1*", url)
        ),
        default=0,
    )

    features.update({
        "registered_domain_length": len(
            registered_domain
        ),

        "registered_domain_entropy": entropy(
            registered_domain
        ),

        "hostname_digit_ratio": sum(
            c.isdigit() for c in host
        ) / max(len(host), 1),

        "hostname_hyphen_count": host.count("-"),

        "max_hostname_label_length": max(
            map(len, labels), default=0
        ),

        "suspicious_keyword_count": sum(
            keyword in text
            for keyword in SUSPICIOUS_KEYWORDS
        ),

        "query_parameter_count": sum(
            bool(part)
            for part in parsed.query.split("&")
        ),

        "nonstandard_port": int(
            port is not None
            and port != (
                443 if parsed.scheme == "https" else 80
            )
        ),

        "has_explicit_port": int(port is not None),

        "fragment_length": len(parsed.fragment),

        "max_repeated_character_length": max_repeat,

        "hostname_label_count": len(labels),

        "path_entropy": entropy(parsed.path),

        "query_entropy": entropy(parsed.query),

        "encoded_character_ratio": (
            features["encoded_char_count"]
            / max(len(url), 1)
        ),

        "non_ascii_character_count": sum(
            ord(c) > 127 for c in url
        ),
    })

    return features
