from pathlib import Path

import joblib

from sqlalchemy import select

from backend.app.core.config import settings
from backend.app.db.session import SessionLocal
from backend.app.models.entities import ModelVersion

ROOT = Path(__file__).resolve().parents[1]

artifact = joblib.load(ROOT / settings.model_path)

with SessionLocal() as db:
    models = db.scalars(
        select(ModelVersion).with_for_update()
    ).all()

    target = next(
        (m for m in models if m.version == artifact["version"]),
        None,
    )

    if target is None:
        raise RuntimeError("Configured model is not registered")

    if target.threshold != artifact["threshold"]:
        raise RuntimeError("Model threshold mismatch")

    if target.metrics.get("held_out_test", {}).get("f1", 0) < 0.92:
        raise RuntimeError("Model does not meet F1 requirement")

    for model in models:
        model.is_active = model.id == target.id

    db.commit()

print("Active model synchronized:", artifact["version"])
