import re
import math
import ipaddress
from collections import Counter
from urllib.parse import urlsplit

import tldextract


extractor = tldextract.TLDExtract(
    suffix_list_urls=(),
    include_psl_private_domains=True,
)


def entropy(value):
    if not value:
        return 0.0

    counts = Counter(value)
    length = len(value)

    return -sum(
        (count / length) * math.log2(count / length)
        for count in counts.values()
    )


def extract_features(url):
    parsed = urlsplit(url)
    host = parsed.hostname or ""

    if parsed.scheme not in {"http", "https"} or not host:
        raise ValueError("Invalid HTTP or HTTPS URL")

    domain = extractor(host)
    length = max(len(url), 1)

    try:
        ipaddress.ip_address(host)
        is_ip = 1
    except ValueError:
        is_ip = 0

    return {
        "url_length": len(url),
        "hostname_length": len(host),
        "path_length": len(parsed.path),
        "query_length": len(parsed.query),
        "subdomain_count": len(
            domain.subdomain.split(".")
        ) if domain.subdomain else 0,
        "tld_length": len(domain.suffix),
        "is_https": int(parsed.scheme == "https"),
        "is_ip_address": is_ip,
        "digit_count": sum(c.isdigit() for c in url),
        "digit_ratio": sum(c.isdigit() for c in url) / length,
        "letter_ratio": sum(c.isalpha() for c in url) / length,
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "at_count": url.count("@"),
        "slash_count": url.count("/"),
        "question_count": url.count("?"),
        "equals_count": url.count("="),
        "ampersand_count": url.count("&"),
        "percent_count": url.count("%"),
        "encoded_char_count": len(
            re.findall(r"%[0-9a-fA-F]{2}", url)
        ),
        "special_char_ratio": sum(
            not c.isalnum() for c in url
        ) / length,
        "url_entropy": entropy(url),
        "hostname_entropy": entropy(host),
        "has_punycode": int("xn--" in host),
        "has_userinfo": int(parsed.username is not None),
        "path_depth": len(
            [part for part in parsed.path.split("/") if part]
        ),
    }
