import json
from pathlib import Path

from sqlalchemy import select

from backend.app.db.session import SessionLocal
from backend.app.models.entities import (
    User,
    ModelVersion,
    DomainPolicy,
)

ROOT = Path(__file__).resolve().parents[1]


def main():
    metrics = json.loads(
        (ROOT / "models/final_metrics.json").read_text(
            encoding="utf-8-sig"
        )
    )

    policies = json.loads(
        (
            ROOT / "backend/app/core/domain_policies.json"
        ).read_text(encoding="utf-8-sig")
    )

    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(
                User.email == "demo@phishguard.example"
            )
        )

        if user is None:
            db.add(User(
                email="demo@phishguard.example",
                role="user",
            ))

        version = db.scalar(
            select(ModelVersion).where(
                ModelVersion.version == metrics["version"]
            )
        )

        if version is None:
            db.add(ModelVersion(
                version=metrics["version"],
                artifact_path="models/final.joblib",
                metrics=metrics,
                threshold=metrics["threshold"],
                is_active=True,
            ))

        first_install = user is None
        if first_install:
            seen = set()

            for key, policy in [
                ("allowlist", "allow"),
                ("blocklist", "block"),
            ]:
                for domain in policies[key]:
                    if domain in seen:
                        continue

                    seen.add(domain)

                    existing = db.scalar(
                        select(DomainPolicy).where(
                            DomainPolicy.domain == domain
                        )
                    )

                    if existing is None:
                        db.add(DomainPolicy(
                            domain=domain,
                            policy=policy,
                            reason="Initial development policy",
                        ))

        db.commit()

    print("Demo user registered")
    print("Final model version registered")
    print("Initial domain policies imported")
    print("Database seeding successful")


if __name__ == "__main__":
    main()
