import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import pandas as pd
import sklearn

from sklearn.ensemble import RandomForestClassifier

from ml.features.features_v3 import extract_v3_features
from ml.features.advanced_features import extract_advanced_features
from ml.features.url_features import extractor
from ml.training.train_baseline import evaluate

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"
MODELS = ROOT / "models"

VERSION = "0.4.0"
RANDOM_STATE = 42
THRESHOLD = 0.5


def domain_key(url):
    host = urlsplit(url).hostname or ""
    domain = extractor(host)

    if domain.domain and domain.suffix:
        return f"{domain.domain}.{domain.suffix}"

    return host


def extract_matrix(df, pipeline):
    return pd.DataFrame([
        pipeline(url) for url in df["url"]
    ])


def augment_benign(train, validation, test):
    reserved_domains = {
        domain_key(url)
        for url in pd.concat([
            validation["url"],
            test["url"],
        ])
    }

    phishing_domains = {
        domain_key(url)
        for url in train.loc[
            train["label"] == 1, "url"
        ]
    }

    benign = train[train["label"] == 0].copy()

    benign["domain"] = benign["url"].map(domain_key)

    benign = benign[
        ~benign["domain"].isin(
            reserved_domains | phishing_domains
        )
    ]

    benign = benign.drop_duplicates("domain")

    benign = benign.sample(
        n=min(20000, len(benign)),
        random_state=RANDOM_STATE,
    )

    templates = [
        "/search?q=python+documentation&page=2",
        "/products?category=electronics&sort=price",
        "/docs/getting-started/installation",
        "/about/company/team",
        "/articles/2026/12/technology",
        "/help/account/settings",
        "/resources/downloads?version=2",
        "/contact?source=website",
    ]

    generated = []

    for index, url in enumerate(benign["url"]):
        parsed = urlsplit(url)

        if not parsed.hostname:
            continue

        base = f"{parsed.scheme}://{parsed.netloc}"

        generated.append({
            "url": base + templates[
                index % len(templates)
            ],
            "label": 0,
        })

    synthetic = pd.DataFrame(
        generated,
        columns=["url", "label"],
    )

    synthetic = synthetic.drop_duplicates("url")

    synthetic = synthetic[
        ~synthetic["url"].isin(train["url"])
    ]

    assert not {
        domain_key(url)
        for url in synthetic["url"]
    }.intersection(reserved_domains)

    return synthetic


def diagnostic(model, features, pipeline):
    path = ROOT / "docs/day4_benign_baseline.csv"

    if not path.exists():
        return None

    df = pd.read_csv(path)

    urls = df["URL"].dropna().unique()

    X = pd.DataFrame([
        pipeline(url) for url in urls
    ])[features]

    scores = model.predict_proba(X)[:, 1]

    flagged = int((scores >= THRESHOLD).sum())

    return {
        "samples": len(urls),
        "false_positives": flagged,
        "false_positive_rate": float(
            flagged / len(urls)
        ),
    }


def main():
    start = time.perf_counter()

    train = pd.read_csv(DATA / "train.csv")
    validation = pd.read_csv(DATA / "validation.csv")
    test = pd.read_csv(DATA / "test.csv")

    synthetic = augment_benign(
        train, validation, test
    )

    combined = pd.concat(
        [train, synthetic],
        ignore_index=True,
    )

    print(
        f"Original training samples: {len(train)}",
        flush=True,
    )

    print(
        f"Synthetic benign samples: {len(synthetic)}",
        flush=True,
    )

    print("Extracting training features...", flush=True)

    X_train = extract_matrix(
        combined, extract_v3_features
    )

    X_val = extract_matrix(
        validation, extract_v3_features
    )

    assert X_train.shape[1] == 47
    assert not X_train.isna().any().any()

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=20,
        min_samples_leaf=2,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    print("Training candidate model...", flush=True)

    model.fit(X_train, combined["label"])

    features = X_train.columns.tolist()

    validation_metrics = evaluate(
        model,
        X_val[features],
        validation["label"],
    )

    print(
        "Candidate configuration frozen.",
        flush=True,
    )

    X_test = extract_matrix(
        test, extract_v3_features
    )

    test_metrics = evaluate(
        model,
        X_test[features],
        test["label"],
    )

    active = joblib.load(
        MODELS / "final.joblib"
    )

    old_diagnostic = diagnostic(
        active["model"],
        active["features"],
        extract_advanced_features,
    )

    new_diagnostic = diagnostic(
        model,
        features,
        extract_v3_features,
    )

    artifact = {
        "model": model,
        "features": features,
        "threshold": THRESHOLD,
        "version": VERSION,
        "model_name": "augmented_random_forest",
        "feature_pipeline": "v3",
    }

    report = {
        "version": VERSION,
        "status": "candidate",
        "is_active": False,
        "feature_count": len(features),
        "threshold": THRESHOLD,
        "original_training_samples": len(train),
        "synthetic_benign_samples": len(synthetic),
        "total_training_samples": len(combined),
        "validation": validation_metrics,
        "held_out_test": test_metrics,
        "active_model_benign_diagnostic": old_diagnostic,
        "candidate_benign_diagnostic": new_diagnostic,
        "acceptance_target_f1": 0.92,
        "acceptance_target_met": (
            test_metrics["f1"] >= 0.92
        ),
        "sklearn_version": sklearn.__version__,
        "elapsed_seconds": round(
            time.perf_counter() - start, 2
        ),
    }

    joblib.dump(
        artifact,
        MODELS / f"candidate_v{VERSION}.joblib",
    )

    output = (
        MODELS / f"candidate_v{VERSION}_metrics.json"
    )

    output.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=4))

    print(
        "Candidate saved. Active model unchanged.",
        flush=True,
    )


if __name__ == "__main__":
    main()
