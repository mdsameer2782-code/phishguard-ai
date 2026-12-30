from pathlib import Path

path = Path("backend/app/services/explanation_service.py")
source = path.read_text(encoding="utf-8-sig")

if "from ml.features.features_v3 import" not in source:
    source = (
        "from ml.features.features_v3 import extract_v3_features\n"
        "from ml.features.url_features import extract_features\n"
        + source
    )

old = "    features = extract_advanced_features(url)"

new = '''    pipelines = {
        "baseline": extract_features,
        "advanced": extract_advanced_features,
        "v3": extract_v3_features,
    }

    pipeline_name = artifact.get("feature_pipeline", "advanced")

    if pipeline_name not in pipelines:
        raise RuntimeError(
            f"Unsupported feature pipeline: {pipeline_name}"
        )

    features = pipelines[pipeline_name](url)

    missing = set(feature_names) - set(features)

    if missing:
        raise RuntimeError(
            f"Missing model features: {sorted(missing)}"
        )'''

if old in source:
    source = source.replace(old, new, 1)
else:
    assert "pipelines = {" in source

path.write_text(source, encoding="utf-8")

print("Model pipeline compatibility updated.")
print("Active model unchanged.")
