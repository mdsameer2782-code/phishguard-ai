import argparse
from pathlib import Path

import joblib
from sqlalchemy import select

from backend.app.db.session import SessionLocal
from backend.app.models.entities import ModelVersion

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(
        description="Select a registered model for deployment"
    )

    parser.add_argument("--version", required=True)
    args = parser.parse_args()

    with SessionLocal() as db:
        models = db.scalars(
            select(ModelVersion).with_for_update()
        ).all()

        target = next(
            (m for m in models if m.version == args.version),
            None,
        )

        if target is None:
            raise RuntimeError("Model version not registered")

        artifact_path = ROOT / target.artifact_path

        if not artifact_path.is_file():
            raise RuntimeError("Model artifact missing")

        artifact = joblib.load(artifact_path)

        if artifact["version"] != target.version:
            raise RuntimeError("Artifact version mismatch")

        if artifact["threshold"] != target.threshold:
            raise RuntimeError("Artifact threshold mismatch")

        metrics = target.metrics or {}
        f1 = metrics.get("held_out_test", {}).get("f1", 0)

        if f1 < 0.92:
            raise RuntimeError("Model fails required F1 target")

        for model in models:
            model.is_active = model.id == target.id

        db.commit()

        print("Selected model:", target.version)
        print("Artifact:", target.artifact_path)
        print("Threshold:", target.threshold)
        print("Held-out F1:", f1)
        print("API configuration and restart required.")


if __name__ == "__main__":
    main()
