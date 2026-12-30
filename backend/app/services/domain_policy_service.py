import json
import ipaddress

from pathlib import Path
from urllib.parse import urlsplit


POLICY_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "domain_policies.json"
)


def normalize_domain(domain):
    domain = domain.strip().lower().rstrip(".")

    if not domain:
        raise ValueError("Domain cannot be empty")

    try:
        return str(ipaddress.ip_address(domain))
    except ValueError:
        return domain.encode("idna").decode("ascii")


def extract_hostname(url):
    if any(
        character.isspace()
        or ord(character) < 32
        or character == "\\"
        for character in url
    ):
        raise ValueError("Invalid URL characters")

    parsed = urlsplit(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported")

    if not parsed.hostname:
        raise ValueError("URL must contain a hostname")

    if parsed.username is not None:
        raise ValueError("Embedded credentials are not supported")

    # Validate the port.
    _ = parsed.port

    return normalize_domain(parsed.hostname)


def load_policies():
    with open(
        POLICY_PATH,
        "r",
        encoding="utf-8-sig",
    ) as file:
        policies = json.load(file)

    return {
        "allowlist": {
            normalize_domain(domain)
            for domain in policies["allowlist"]
        },
        "blocklist": {
            normalize_domain(domain)
            for domain in policies["blocklist"]
        },
    }


def domain_matches(hostname, domain):
    if hostname == domain:
        return True

    try:
        ipaddress.ip_address(domain)
        return False
    except ValueError:
        return hostname.endswith("." + domain)


def check_domain_policy(url):
    hostname = extract_hostname(url)
    policies = load_policies()

    for domain in sorted(policies["allowlist"]):
        if domain_matches(hostname, domain):
            return {
                "domain": hostname,
                "matched_domain": domain,
                "policy": "allow",
                "verdict": "benign",
                "decision_source": "allowlist",
                "reasons": [
                    "This domain matches an approved allow-list entry.",
                    "The allow-list policy overrides model predictions.",
                ],
            }

    for domain in sorted(policies["blocklist"]):
        if domain_matches(hostname, domain):
            return {
                "domain": hostname,
                "matched_domain": domain,
                "policy": "block",
                "verdict": "phishing",
                "decision_source": "blocklist",
                "reasons": [
                    "This domain matches a blocked domain entry.",
                    "The block-list policy overrides model predictions.",
                ],
            }

    return None
