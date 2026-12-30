from sqlalchemy import select

from backend.app.models.entities import DomainPolicy

from backend.app.services.domain_policy_service import (
    extract_hostname,
    domain_matches,
)


def check_database_policy(db, url):
    hostname = extract_hostname(url)

    policies = db.scalars(
        select(DomainPolicy)
    ).all()

    for policy_type in ("allow", "block"):
        for policy in policies:
            if policy.policy != policy_type:
                continue

            if not domain_matches(hostname, policy.domain):
                continue

            allowed = policy_type == "allow"

            return {
                "url": url,
                "domain": hostname,
                "matched_domain": policy.domain,
                "verdict": "benign" if allowed else "phishing",
                "phishing_score": None,
                "threshold": None,
                "model_version": None,
                "decision_source": (
                    "allowlist" if allowed else "blocklist"
                ),
                "reasons": [
                    (
                        "This domain matches an approved allow-list entry."
                        if allowed else
                        "This domain matches a blocked domain entry."
                    ),
                    "The domain policy overrides model predictions.",
                ],
                "feature_contributions": [],
                "explanation_method": "domain_policy",
                "cache_hit": False,
            }

    return None
