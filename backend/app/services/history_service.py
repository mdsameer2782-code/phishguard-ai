from urllib.parse import urlsplit

from sqlalchemy import select

from backend.app.models.entities import (
    URLCheck,
    User,
    ModelVersion,
)

from backend.app.services.domain_policy_service import (
    extract_hostname,
)


def redact_url(url):
    parsed = urlsplit(url)

    host = parsed.hostname or ""

    if ":" in host:
        host = f"[{host}]"

    if parsed.port is not None:
        host = f"{host}:{parsed.port}"

    return f"{parsed.scheme}://{host}"


def save_prediction(db, url, result):
    user = db.scalar(
        select(User).where(
            User.email == "demo@phishguard.example"
        )
    )

    model = None

    if result.get("model_version"):
        model = db.scalar(
            select(ModelVersion).where(
                ModelVersion.version == result["model_version"]
            )
        )

    record = URLCheck(
        user_id=user.id if user else None,
        model_version_id=model.id if model else None,
        url=redact_url(url),
        domain=extract_hostname(url),
        verdict=result["verdict"],
        score=result.get("phishing_score"),
        reasons=result.get("reasons", []),
        decision_source=result["decision_source"],
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return record.id
