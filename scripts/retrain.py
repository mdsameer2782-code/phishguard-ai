import argparse
import json
import re
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from sklearn.ensemble import RandomForestClassifier

from backend.app.db.session import SessionLocal
from backend.app.models.entities import ReviewedTrainingSample
from backend.app.services.domain_policy_service import extract_hostname
from sqlalchemy import select

from ml.training.retrain_candidate import (
    domain_key,
    extract_matrix,
    augment_benign,
)

from ml.features.features_v3 import extract_v3_features
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)


def evaluate(model, X, y, threshold):
    positive_index = list(model.classes_).index(1)
    probabilities = model.predict_proba(X)[:, positive_index]
    predictions = (probabilities >= threshold).astype(int)

    return {
        "samples": int(len(y)),
        "accuracy": float(accuracy_score(y, predictions)),
        "precision": float(precision_score(
            y, predictions, zero_division=0
        )),
        "recall": float(recall_score(
            y, predictions, zero_division=0
        )),
        "f1": float(f1_score(
            y, predictions, zero_division=0
        )),
        "roc_auc": float(roc_auc_score(y, probabilities)),
        "confusion_matrix": confusion_matrix(
            y, predictions, labels=[0, 1]
        ).tolist(),
    }


ROOT = Path(__file__).resolve().parents[1]


def load_reviewed_samples():
    with SessionLocal() as db:
        records = db.scalars(
            select(ReviewedTrainingSample)
        ).all()

        return [
            {"url": row.url, "label": row.label}
            for row in records
        ]


def load_public_feed(path):
    records = []

    for line in Path(path).read_text(
        encoding="utf-8-sig"
    ).splitlines():
        url = line.strip()

        if not url or url.startswith("#"):
            continue

        try:
            extract_hostname(url)
        except ValueError:
            continue

        records.append({
            "url": url,
            "label": 1,
        })

    return records


def main():
    parser = argparse.ArgumentParser(
        description="Train an inactive phishing detection candidate"
    )

    parser.add_argument("--version", required=True)
    parser.add_argument(
        "--feed",
        action="append",
        default=[],
        help="Verified phishing feed text file, one URL per line",
    )

    args = parser.parse_args()

    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        parser.error("Use a semantic version such as 0.6.0")

    models = ROOT / "models"
    artifact_path = models / f"candidate_v{args.version}.joblib"
    metrics_path = models / f"candidate_v{args.version}_metrics.json"

    if artifact_path.exists() or metrics_path.exists():
        parser.error("Model version already exists")

    data = ROOT / "data/processed"

    train = pd.read_csv(data / "train.csv")
    validation = pd.read_csv(data / "validation.csv")
    test = pd.read_csv(data / "test.csv")

    reviewed = load_reviewed_samples()
    feed_records = []

    for path in args.feed:
        feed_records.extend(load_public_feed(path))

    reserved = set(
        pd.concat([
            validation["url"],
            test["url"],
        ]).map(domain_key)
    )

    additional = pd.DataFrame(
        reviewed + feed_records,
        columns=["url", "label"],
    )

    if not additional.empty:
        additional = additional[
            ~additional["url"].map(domain_key).isin(reserved)
        ]

    synthetic = augment_benign(train, validation, test)

    combined = pd.concat(
        [train, synthetic, additional],
        ignore_index=True,
    )

    conflicts = combined.groupby("url")["label"].nunique()
    conflicts = set(conflicts[conflicts > 1].index)

    combined = combined[
        ~combined["url"].isin(conflicts)
    ].drop_duplicates(subset=["url"])

    assert not (
        set(combined["url"].map(domain_key)) & reserved
    ), "Evaluation domain leakage detected"

    for name, frame in [
        ("training", combined),
        ("validation", validation),
        ("test", test),
    ]:
        labels = pd.to_numeric(frame["label"], errors="raise")

        if not labels.isin([0, 1]).all():
            raise ValueError(f"Invalid labels in {name} dataset")

        frame["label"] = labels.astype("int64")

        print(f"{name}: {len(frame)} samples")
        print(f"Label dtype: {frame['label'].dtype}")
        print(frame["label"].value_counts().to_dict())

    X_train = extract_matrix(combined, extract_v3_features)
    X_val = extract_matrix(validation, extract_v3_features)
    X_test = extract_matrix(test, extract_v3_features)

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=20,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train, combined["label"])

    threshold = 0.90

    val_metrics = evaluate(
        model, X_val, validation["label"], threshold
    )

    test_metrics = evaluate(
        model, X_test, test["label"], threshold
    )

    artifact = {
        "model": model,
        "features": list(X_train.columns),
        "threshold": threshold,
        "version": args.version,
        "model_name": "reviewed_random_forest",
        "feature_pipeline": "v3",
    }

    metrics = {
        "version": args.version,
        "status": "candidate",
        "is_active": False,
        "selected_model": artifact["model_name"],
        "feature_count": len(artifact["features"]),
        "threshold": threshold,
        "training_samples": len(combined),
        "validation_samples": len(validation),
        "test_samples": len(test),
        "reviewed_samples_received": len(reviewed),
        "feed_samples_received": len(feed_records),
        "additional_samples_after_domain_filter": len(additional),
        "conflicting_urls_removed": len(conflicts),
        "validation": val_metrics,
        "held_out_test": test_metrics,
        "acceptance_target_f1": 0.92,
        "acceptance_target_met": test_metrics["f1"] >= 0.92,
        "sklearn_version": sklearn.__version__,
        "comparison": [],
    }

    joblib.dump(artifact, artifact_path)

    metrics_path.write_text(
        json.dumps(metrics, indent=4),
        encoding="utf-8",
    )

    print(json.dumps(metrics, indent=2))
    print("Candidate saved:", artifact_path)
    print("Active model unchanged.")


if __name__ == "__main__":
    main()
