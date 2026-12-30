import json
from pathlib import Path

from sqlalchemy import select

from backend.app.db.session import SessionLocal
from backend.app.models.entities import ModelVersion

ROOT = Path(__file__).resolve().parents[1]

candidates = [
    "release_v0.5.0",
    "candidate_v0.6.0",
]

with SessionLocal() as db:
    for name in candidates:
        artifact = ROOT / "models" / f"{name}.joblib"

        assert artifact.is_file(), f"Missing {artifact.name}"

        metrics = json.loads(
            (ROOT / "models" / f"{name}_metrics.json")
            .read_text(encoding="utf-8-sig")
        )

        existing = db.scalar(
            select(ModelVersion).where(
                ModelVersion.version == metrics["version"]
            )
        )

        if existing is None:
            db.add(ModelVersion(
                version=metrics["version"],
                artifact_path=f"models/{name}.joblib",
                metrics=metrics,
                threshold=metrics["threshold"],
                is_active=False,
            ))

            print("Registered:", metrics["version"])
        else:
            print("Already registered:", metrics["version"])

    db.commit()

print("Active model unchanged.")
