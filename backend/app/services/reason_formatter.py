FEATURE_DESCRIPTIONS = {
    "url_length": "The length of the web address",
    "hostname_length": "The length of the website name",
    "path_length": "The length of the address after the website name",
    "query_length": "The length of the URL parameters",
    "subdomain_count": "The number of subdomains",
    "tld_length": "The length of the domain extension",
    "digit_count": "The number of digits in the address",
    "digit_ratio": "The proportion of digits in the address",
    "letter_ratio": "The proportion of letters in the address",
    "dot_count": "The number of dots in the address",
    "hyphen_count": "The number of hyphens in the address",
    "at_count": "The number of @ symbols",
    "slash_count": "The number of slashes",
    "question_count": "The number of question marks",
    "equals_count": "The number of equals signs",
    "ampersand_count": "The number of ampersands",
    "percent_count": "The number of percent signs",
    "encoded_char_count": "The number of encoded characters",
    "special_char_ratio": "The proportion of special characters",
    "url_entropy": "The complexity of the web address",
    "hostname_entropy": "The complexity of the website name",
    "path_depth": "The number of sections in the URL path",
    "registered_domain_length": "The length of the registered domain",
    "registered_domain_entropy": "The complexity of the registered domain",
    "hostname_digit_ratio": "The proportion of digits in the website name",
    "hostname_hyphen_count": "The number of hyphens in the website name",
    "max_hostname_label_length": "The longest section of the website name",
    "suspicious_keyword_count": "The number of security and account-related words",
    "query_parameter_count": "The number of URL parameters",
    "fragment_length": "The length of the URL fragment",
    "max_repeated_character_length": "The pattern of repeated characters",
    "hostname_label_count": "The number of sections in the website name",
    "path_entropy": "The complexity of the URL path",
    "query_entropy": "The complexity of the URL parameters",
    "encoded_character_ratio": "The proportion of encoded characters",
    "non_ascii_character_count": "The number of non-standard characters",
}

BINARY_DESCRIPTIONS = {
    "is_https": (
        "The address does not use HTTPS",
        "The address uses HTTPS",
    ),
    "is_ip_address": (
        "The address uses a hostname rather than a raw IP address",
        "The address uses a raw IP address",
    ),
    "has_punycode": (
        "The website name does not contain Punycode",
        "The website name contains Punycode",
    ),
    "has_userinfo": (
        "The address contains no embedded user information",
        "The address contains embedded user information",
    ),
    "nonstandard_port": (
        "The address does not specify a nonstandard port",
        "The address specifies a nonstandard port",
    ),
    "has_explicit_port": (
        "The address does not specify an explicit port",
        "The address specifies an explicit port",
    ),
}


def format_reason(feature, value, contribution):
    if feature in BINARY_DESCRIPTIONS:
        description = BINARY_DESCRIPTIONS[feature][int(bool(value))]
    else:
        description = FEATURE_DESCRIPTIONS.get(
            feature,
            feature.replace("_", " ").capitalize(),
        )

    if contribution > 0:
        return (
            f"{description} increased the model's "
            "estimated phishing risk."
        )

    if contribution < 0:
        return (
            f"{description} reduced the model's "
            "estimated phishing risk."
        )

    return (
        f"{description} had no measurable effect "
        "on the model's prediction."
    )
