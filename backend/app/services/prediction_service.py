from backend.app.services.domain_policy_service import (
    check_domain_policy,
)

from backend.app.services.explanation_service import (
    explain_prediction,
    load_artifact,
)

from backend.app.services.cache_service import (
    get_cached_prediction,
    cache_prediction,
)


def predict_url(url, db=None):
    if db is not None:
        from backend.app.services.database_policy_service import (
            check_database_policy,
        )

        policy = check_database_policy(db, url)

        if policy is not None:
            return policy

    else:
        policy = check_domain_policy(url)

        if policy is not None:
            return {
                "url": url,
                "domain": policy["domain"],
                "matched_domain": policy["matched_domain"],
                "verdict": policy["verdict"],
                "phishing_score": None,
                "threshold": None,
                "model_version": None,
                "decision_source": policy["decision_source"],
                "reasons": policy["reasons"],
                "feature_contributions": [],
                "explanation_method": "domain_policy",
                "cache_hit": False,
            }

    artifact = load_artifact()
    version = artifact["version"]

    cached = get_cached_prediction(url, version)

    if cached is not None:
        return cached

    result = explain_prediction(url)
    result["cache_hit"] = False

    cache_prediction(url, version, result)

    return result
