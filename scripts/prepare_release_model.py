import json
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

artifact = joblib.load(
    MODELS / "candidate_v0.4.0.joblib"
)

evaluation = json.loads(
    (ROOT / "docs/day5_candidate_evaluation.json")
    .read_text(encoding="utf-8-sig")
)

assert evaluation["version"] == artifact["version"]
assert evaluation["f1"] >= 0.92
assert evaluation["threshold"] == 0.90

artifact["version"] = "0.5.0"
artifact["threshold"] = 0.90

metrics = json.loads(
    (MODELS / "candidate_v0.4.0_metrics.json")
    .read_text(encoding="utf-8-sig")
)

metrics.update({
    "version": "0.5.0",
    "status": "candidate",
    "is_active": False,
    "threshold": 0.90,
    "selected_model": artifact["model_name"],
    "training_samples": metrics["total_training_samples"],
    "validation_samples": 33625,
    "test_samples": evaluation["samples"],
    "held_out_test": evaluation,
    "acceptance_target_met": True,
    "diagnostic_false_positives": 8,
    "diagnostic_samples": 20,
})

metrics["validation_at_previous_threshold"] = metrics.pop(
    "validation"
)

joblib.dump(
    artifact,
    MODELS / "release_v0.5.0.joblib"
)

(MODELS / "release_v0.5.0_metrics.json").write_text(
    json.dumps(metrics, indent=4),
    encoding="utf-8",
)

print("Release candidate: 0.5.0")
print("Features:", len(artifact["features"]))
print("Threshold:", artifact["threshold"])
print("Held-out F1:", evaluation["f1"])
print("Active model unchanged.")
