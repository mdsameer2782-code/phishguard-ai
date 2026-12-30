import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
)

from ml.features.features_v3 import extract_v3_features

ROOT = Path(__file__).resolve().parents[1]

artifact = joblib.load(
    ROOT / "models/candidate_v0.4.0.joblib"
)

model = artifact["model"]
threshold = 0.90

test = pd.read_csv(
    ROOT / "data/processed/test.csv"
)

X = pd.DataFrame([
    extract_v3_features(url)
    for url in test["url"]
])[artifact["features"]]

class_index = list(model.classes_).index(1)

scores = model.predict_proba(X)[:, class_index]
predictions = (scores >= threshold).astype(int)

y = test["label"]

report = {
    "version": artifact["version"],
    "threshold": threshold,
    "samples": len(test),
    "accuracy": float(accuracy_score(y, predictions)),
    "precision": float(precision_score(y, predictions)),
    "recall": float(recall_score(y, predictions)),
    "f1": float(f1_score(y, predictions)),
    "roc_auc": float(roc_auc_score(y, scores)),
    "confusion_matrix": confusion_matrix(
        y, predictions, labels=[0, 1]
    ).tolist(),
}

report["acceptance_target_met"] = report["f1"] >= 0.92

output = ROOT / "docs/day5_candidate_evaluation.json"

output.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8",
)

print(json.dumps(report, indent=4))
print("Evaluation completed. Active model unchanged.")
