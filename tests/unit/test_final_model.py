import json
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[2]


def load_metrics():
    return json.loads(
        (ROOT / "models/final_metrics.json").read_text(
            encoding="utf-8"
        )
    )


def test_held_out_f1_target():
    metrics = load_metrics()

    assert metrics["held_out_test"]["f1"] >= 0.92
    assert metrics["acceptance_target_met"] is True


def test_test_dataset_size():
    metrics = load_metrics()

    assert metrics["test_samples"] == 33624
    assert metrics["held_out_test"]["samples"] == 33624


def test_confusion_matrix_consistency():
    metrics = load_metrics()["held_out_test"]

    tn, fp = metrics["confusion_matrix"][0]
    fn, tp = metrics["confusion_matrix"][1]

    assert tn + fp + fn + tp == metrics["samples"]

    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    f1 = 2 * precision * recall / (precision + recall)

    assert abs(precision - metrics["precision"]) < 1e-9
    assert abs(recall - metrics["recall"]) < 1e-9
    assert abs(f1 - metrics["f1"]) < 1e-9


def test_final_model_artifact():
    artifact = joblib.load(
        ROOT / "models/final.joblib"
    )

    assert artifact["version"] == "0.2.0"
    assert len(artifact["features"]) == 42
    assert artifact["threshold"] == 0.5
    assert artifact["model_name"] == "advanced_random_forest"
    assert artifact["model"].n_features_in_ == 42


def test_domain_leakage_report():
    stats = json.loads(
        (
            ROOT / "data/processed/dataset_statistics.json"
        ).read_text(encoding="utf-8-sig")
    )

    assert stats["domain_leakage"] is False
