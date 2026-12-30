import json
from pathlib import Path
from sqlalchemy import select
from backend.app.db.session import SessionLocal
from backend.app.models.entities import ModelVersion

ROOT = Path(__file__).resolve().parents[1]

def main():
    metrics = json.loads(
        (ROOT / "models/candidate_v0.4.0_metrics.json")
        .read_text(encoding="utf-8-sig")
    )

    with SessionLocal() as db:
        model = db.scalar(
            select(ModelVersion).where(
                ModelVersion.version == metrics["version"]
            )
        )

        if model is None:
            db.add(ModelVersion(
                version=metrics["version"],
                artifact_path="models/candidate_v0.4.0.joblib",
                metrics=metrics,
                threshold=metrics["threshold"],
                is_active=False,
            ))
        else:
            if model.is_active:
                raise RuntimeError("Candidate is already active")
            model.metrics = metrics

        db.commit()

    print("Candidate registered successfully")
    print("Active model unchanged")

if __name__ == "__main__":
    main()
