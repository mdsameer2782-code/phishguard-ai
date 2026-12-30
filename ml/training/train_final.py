import json
import time
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)

from ml.features.advanced_features import (
    extract_advanced_features,
)
from ml.training.train_baseline import evaluate

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"
MODELS = ROOT / "models"

RANDOM_STATE = 42
THRESHOLD = 0.5


def load_features(filename):
    df = pd.read_csv(DATA / filename)

    print(
        f"Extracting features: {filename}",
        flush=True,
    )

    rows = [
        extract_advanced_features(url)
        for url in df["url"]
    ]

    X = pd.DataFrame(rows)
    y = df["label"]

    assert X.shape[1] == 42
    assert not X.isna().any().any()

    return X, y


def main():
    start = time.perf_counter()

    MODELS.mkdir(parents=True, exist_ok=True)

    X_train, y_train = load_features("train.csv")
    X_val, y_val = load_features("validation.csv")

    baseline = joblib.load(
        MODELS / "baseline.joblib"
    )

    candidates = [
        {
            "name": "baseline_hist_gradient_boosting",
            "model": baseline["model"],
            "features": baseline["features"],
            "pretrained": True,
        },
        {
            "name": "advanced_hist_gradient_boosting",
            "model": HistGradientBoostingClassifier(
                max_iter=200,
                learning_rate=0.1,
                max_leaf_nodes=31,
                random_state=RANDOM_STATE,
                early_stopping=False,
            ),
            "features": X_train.columns.tolist(),
            "pretrained": False,
        },
        {
            "name": "advanced_random_forest",
            "model": RandomForestClassifier(
                n_estimators=150,
                max_depth=20,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
            "features": X_train.columns.tolist(),
            "pretrained": False,
        },
    ]

    comparison = []

    for candidate in candidates:
        name = candidate["name"]
        model = candidate["model"]
        features = candidate["features"]

        print(f"\nEvaluating: {name}", flush=True)

        model_start = time.perf_counter()

        if not candidate["pretrained"]:
            model.fit(X_train[features], y_train)

        metrics = evaluate(
            model,
            X_val[features],
            y_val,
        )

        candidate["validation"] = metrics

        comparison.append({
            "model": name,
            "feature_count": len(features),
            "validation": metrics,
            "elapsed_seconds": round(
                time.perf_counter() - model_start, 2
            ),
        })

        print(json.dumps(metrics, indent=4))

    best = max(
        candidates,
        key=lambda item: item["validation"]["f1"],
    )

    print(
        f"\nSelected model: {best['name']}",
        flush=True,
    )

    model = best["model"]
    features = best["features"]

    artifact = {
        "model": model,
        "features": features,
        "threshold": THRESHOLD,
        "version": "0.2.0",
        "model_name": best["name"],
        "feature_pipeline": (
            "advanced" if len(features) == 42
            else "baseline"
        ),
    }

    joblib.dump(
        artifact,
        MODELS / "final.joblib",
    )

    print(
        "Model selection frozen. "
        "Starting held-out evaluation.",
        flush=True,
    )

    X_test, y_test = load_features("test.csv")

    test_metrics = evaluate(
        model,
        X_test[features],
        y_test,
    )

    report = {
        "version": "0.2.0",
        "selected_model": best["name"],
        "selection_metric": "validation_f1",
        "feature_count": len(features),
        "threshold": THRESHOLD,
        "random_state": RANDOM_STATE,
        "training_samples": len(y_train),
        "validation_samples": len(y_val),
        "test_samples": len(y_test),
        "comparison": comparison,
        "validation": best["validation"],
        "held_out_test": test_metrics,
        "acceptance_target_f1": 0.92,
        "acceptance_target_met": (
            test_metrics["f1"] >= 0.92
        ),
        "sklearn_version": sklearn.__version__,
        "total_seconds": round(
            time.perf_counter() - start, 2
        ),
    }

    with open(
        MODELS / "final_metrics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(report, file, indent=4)

    print("\nFINAL MODEL REPORT")
    print(json.dumps(report, indent=4))

    print("\nFinal model training completed.")


if __name__ == "__main__":
    main()
