from pathlib import Path
import json
import time

import joblib
import pandas as pd
import sklearn

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
)

from ml.features.url_features import extract_features


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"
MODELS = ROOT / "models"


def load_features(filename):
    df = pd.read_csv(DATA / filename)

    print(f"Extracting features: {filename}", flush=True)

    features = pd.DataFrame([
        extract_features(url)
        for url in df["url"]
    ])

    return features, df["label"]


def evaluate(model, X, y):
    probabilities = model.predict_proba(X)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    return {
        "samples": len(y),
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


def main():
    start = time.perf_counter()

    MODELS.mkdir(parents=True, exist_ok=True)

    X_train, y_train = load_features("train.csv")
    X_val, y_val = load_features("validation.csv")

    print("Training baseline model...", flush=True)

    model = HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.1,
        max_leaf_nodes=31,
        random_state=42,
        early_stopping=False,
    )

    model.fit(X_train, y_train)

    metrics = {
        "model": "HistGradientBoostingClassifier",
        "version": "0.1.0",
        "training_samples": len(y_train),
        "feature_count": len(X_train.columns),
        "threshold": 0.5,
        "validation": evaluate(model, X_val, y_val),
        "training_seconds": round(
            time.perf_counter() - start, 2
        ),
        "sklearn_version": sklearn.__version__,
    }

    joblib.dump(
        {
            "model": model,
            "features": X_train.columns.tolist(),
            "threshold": 0.5,
            "version": "0.1.0",
        },
        MODELS / "baseline.joblib",
    )

    with open(
        MODELS / "baseline_metrics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metrics, file, indent=4)

    print(json.dumps(metrics, indent=4))
    print("Baseline training completed successfully.")


if __name__ == "__main__":
    main()
