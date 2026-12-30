import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from ml.features.advanced_features import extract_advanced_features
from ml.features.features_v3 import extract_v3_features

ROOT = Path(__file__).resolve().parents[1]

validation = pd.read_csv(ROOT / "data/processed/validation.csv")
diagnostic = pd.read_csv(ROOT / "docs/day4_benign_baseline.csv")
benign_urls = diagnostic["URL"].dropna().unique()

results = []

for filename, pipeline in [
    ("final.joblib", extract_advanced_features),
    ("candidate_v0.4.0.joblib", extract_v3_features),
]:
    artifact = joblib.load(ROOT / "models" / filename)
    model = artifact["model"]
    features = artifact["features"]
    class_index = list(model.classes_).index(1)

    X_val = pd.DataFrame([
        pipeline(url) for url in validation["url"]
    ])[features]

    X_benign = pd.DataFrame([
        pipeline(url) for url in benign_urls
    ])[features]

    scores = model.predict_proba(X_val)[:, class_index]
    benign_scores = model.predict_proba(X_benign)[:, class_index]

    for threshold in [
        0.50, 0.60, 0.70, 0.80,
        0.85, 0.90, 0.95, 0.97, 0.99
    ]:
        predictions = (scores >= threshold).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            validation["label"],
            predictions,
            labels=[0, 1],
        ).ravel()

        row = {
            "version": artifact["version"],
            "threshold": threshold,
            "validation_f1": round(float(f1_score(
                validation["label"], predictions
            )), 4),
            "precision": round(float(precision_score(
                validation["label"], predictions,
                zero_division=0
            )), 4),
            "recall": round(float(recall_score(
                validation["label"], predictions
            )), 4),
            "validation_fpr": round(float(fp / (fp + tn)), 4),
            "diagnostic_false_positives": int(
                (benign_scores >= threshold).sum()
            ),
            "diagnostic_samples": len(benign_urls),
        }

        results.append(row)

report = pd.DataFrame(results)

print(report.to_string(index=False))

report.to_csv(
    ROOT / "docs/day5_threshold_evaluation.csv",
    index=False,
)

print("\nThreshold evaluation completed.")
print("Active model unchanged.")
