import pytest

from backend.app.services import domain_policy_service
from backend.app.services.domain_policy_service import (
    check_domain_policy,
    extract_hostname,
    domain_matches,
)


def test_allowlisted_domain():
    result = check_domain_policy("https://example.com")
    assert result["verdict"] == "benign"
    assert result["decision_source"] == "allowlist"


def test_blocklisted_domain():
    result = check_domain_policy(
        "https://blocked-phishing.example"
    )
    assert result["verdict"] == "phishing"
    assert result["decision_source"] == "blocklist"


def test_allowlisted_subdomain():
    result = check_domain_policy(
        "https://login.example.com"
    )
    assert result["decision_source"] == "allowlist"


def test_blocklisted_subdomain():
    result = check_domain_policy(
        "https://login.blocked-phishing.example"
    )
    assert result["decision_source"] == "blocklist"


def test_unlisted_domain():
    assert check_domain_policy(
        "https://unknown.example"
    ) is None


def test_fake_suffix():
    assert check_domain_policy(
        "https://example.com.attacker.example"
    ) is None


def test_fake_prefix():
    assert check_domain_policy(
        "https://fakeexample.com"
    ) is None


def test_case_normalization():
    result = check_domain_policy(
        "https://EXAMPLE.COM"
    )
    assert result["decision_source"] == "allowlist"


def test_trailing_dot():
    result = check_domain_policy(
        "https://example.com."
    )
    assert result["decision_source"] == "allowlist"


def test_allowlist_priority(monkeypatch):
    monkeypatch.setattr(
        domain_policy_service,
        "load_policies",
        lambda: {
            "allowlist": {"example.com"},
            "blocklist": {"example.com"},
        },
    )

    result = check_domain_policy("https://example.com")
    assert result["decision_source"] == "allowlist"


def test_invalid_url():
    with pytest.raises(ValueError):
        extract_hostname("invalid-url")


def test_unsupported_protocol():
    with pytest.raises(ValueError):
        extract_hostname("ftp://example.com")


def test_embedded_credentials():
    with pytest.raises(ValueError):
        extract_hostname(
            "https://example.com@attacker.example"
        )


def test_ip_exact_match():
    assert domain_matches("192.0.2.1", "192.0.2.1")
    assert not domain_matches(
        "fake.192.0.2.1", "192.0.2.1"
    )
