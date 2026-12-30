import json
import random
import time
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.features.features_v3 import extract_v3_features
from ml.features.url_features import extractor

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
MODELS = ROOT / "models"
EVAL_PATH = ROOT / "docs/realworld_eval.csv"

VERSION = "0.7.0"
RANDOM_STATE = 42
DEFAULT_THRESHOLD = 0.50

# Realistic benign subdomains (break the 100% www. shortcut without hurting brand signals).
BENIGN_SUBDOMAINS = [
    "docs",
    "blog",
    "news",
    "en",
    "support",
    "help",
    "learn",
    "developer",
    "api",
    "status",
    "shop",
    "community",
    "about",
    "careers",
    "m",
    "wiki",
    "forum",
    "mail",
    "studio",
    "app",
]

# Diverse realistic benign path-only templates (no query).
BENIGN_PATHS = [
    "/about",
    "/about/",
    "/about/company/team",
    "/contact",
    "/pricing/",
    "/docs",
    "/docs/getting-started",
    "/docs/getting-started/installation",
    "/docs/api/v2/reference",
    "/3/library/urllib.parse.html",
    "/3/tutorial/index.html",
    "/en-us/",
    "/en-US/docs/Web/HTTP",
    "/en-gb/products/overview",
    "/wiki/Machine_learning",
    "/wiki/Natural_language_processing",
    "/questions/12345/how-to-parse-url",
    "/questions/tagged/python",
    "/r/Python/",
    "/r/technology/comments/abc123/new_release",
    "/blog/2026/12/engineering-update",
    "/articles/2026/08/cloud-architecture",
    "/news/technology/2026",
    "/news/world",
    "/project/scikit-learn/",
    "/fastapi/fastapi",
    "/org/repository/issues/1234",
    "/org/repository/pull/567",
    "/dp/B09G9FPHY6",
    "/products/category/home-office",
    "/products/electronics/laptop-stand",
    "/learning/security/fundamentals/",
    "/s3/pricing/",
    "/courses/intro-to-data-science",
    "/users/jane-doe/profile",
    "/@author/understanding-ml-123abc",
    "/resources/guides/best-practices.html",
    "/downloads/release-v2.4.0",
    "/careers/software-engineer",
    "/events/2026/developer-summit/",
    "/legal/privacy-policy",
    "/terms-of-service",
    "/help/faq",
    "/help/getting-started",
    "/solutions/enterprise/",
    "/features/analytics",
    "/maps/search/restaurants",
    "/photos/nature/mountains",
    "/videos/tutorial-series",
    "/recipes/sourdough-bread",
]

# Diverse realistic benign path + query templates.
BENIGN_QUERIES = [
    "/search?q=python+documentation",
    "/search?q=software+engineering&page=2",
    "/search?q=fastapi&type=repositories",
    "/search?q=climate+science&lang=en&sort=recent",
    "/s?k=laptop",
    "/s?k=wireless+keyboard&ref=sr_pg_1",
    "/results?search_query=python+tutorial",
    "/jobs/search/?keywords=Python&location=Remote",
    "/item?id=12345678",
    "/models?pipeline_tag=text-classification",
    "/products?category=electronics&sort=price",
    "/products?brand=acme&page=3&in_stock=true",
    "/resources/downloads?version=2&os=linux",
    "/contact?source=website",
    "/articles?tag=ai&year=2026",
    "/docs/search?q=authentication",
    "/catalog?filter=featured&limit=24",
    "/events?month=12&region=apac",
    "/forum/thread?topic=4481&p=2",
    "/browse?genre=documentary&year=2025",
]

# Benign paths on official brand domains only (so the model stops treating
# legitimate brand sign-in pages like accounts.google.com/signin as phishing).
OFFICIAL_BRAND_BENIGN_URLS = [
    "https://google.com",
    "https://google.com/",
    "https://google.com/search?q=weather",
    "https://www.google.com/search?q=machine+learning&hl=en",
    "https://www.google.com/maps/place/San+Francisco",
    "https://mail.google.com/",
    "https://drive.google.com/drive/my-drive",
    "https://accounts.google.com/signin",
    "https://accounts.google.com/ServiceLogin",
    "https://cloud.google.com/compute/docs",
    "https://docs.google.com/document/",
    "https://microsoft.com/en-us/",
    "https://www.microsoft.com/en-us/windows",
    "https://learn.microsoft.com/en-us/azure/",
    "https://login.microsoft.com/",
    "https://account.microsoft.com/account",
    "https://apple.com/iphone/",
    "https://support.apple.com/en-us/102614",
    "https://www.apple.com/shop/buy-mac",
    "https://amazon.com/dp/B09G9FPHY6",
    "https://www.amazon.in/gp/bestsellers/",
    "https://aws.amazon.com/ec2/pricing/",
    "https://paypal.com/us/home",
    "https://www.paypal.com/signin",
    "https://www.paypal.com/us/webapps/mpp/account-selection",
    "https://facebook.com/",
    "https://www.facebook.com/help",
    "https://instagram.com/explore/",
    "https://netflix.com/browse",
    "https://www.netflix.com/title/80057281",
    "https://linkedin.com/feed/",
    "https://www.linkedin.com/jobs/",
    "https://github.com/torvalds/linux",
    "https://github.com/login",
    "https://github.com/features/actions",
    "https://docs.github.com/en/actions",
    "https://dropbox.com/home",
    "https://www.dropbox.com/login",
    "https://outlook.com/",
    "https://yahoo.com/",
    "https://whatsapp.com/download",
    "https://adobe.com/products/photoshop.html",
    "https://helpx.adobe.com/support.html",
    "https://openai.com/research",
    "https://platform.openai.com/docs/overview",
]


def domain_key(url):
    host = urlsplit(url).hostname or ""
    domain = extractor(host)
    if domain.domain and domain.suffix:
        return f"{domain.domain}.{domain.suffix}"
    return host.lower().rstrip(".")


def extract_matrix(urls):
    return pd.DataFrame([extract_v3_features(u) for u in urls])


def format_benign_url(domain, rng):
    """Generate a realistic benign URL matching phishing's structural nuisance rates
    so the classifier cannot rely on www., trailing slash, path, or query shortcuts.

    Target benign distribution (aligned with PhiUSIIL phishing):
      - scheme:       ~93% https, ~7% http
      - host prefix:  ~42% www., ~43% bare apex, ~15% realistic subdomain
      - path/query:   ~58% no path, ~30% path only, ~12% path + query
      - trailing /:   ~32% when no path (path templates already vary trailing /)
    """
    scheme = "http" if rng.random() < 0.07 else "https"

    host_roll = rng.random()
    if host_roll < 0.42:
        host = f"www.{domain}"
    elif host_roll < 0.85:
        host = domain
    else:
        sub = rng.choice(BENIGN_SUBDOMAINS)
        host = f"{sub}.{domain}"

    path_roll = rng.random()
    if path_roll < 0.58:
        tail = "/" if rng.random() < 0.40 else ""
    elif path_roll < 0.88:
        tail = rng.choice(BENIGN_PATHS)
    else:
        tail = rng.choice(BENIGN_QUERIES)

    return f"{scheme}://{host}{tail}"


def build_training_data(train, validation, test, tranco_count=20000):
    rng = random.Random(RANDOM_STATE)

    reserved_domains = set(
        pd.concat([validation["url"], test["url"]]).map(domain_key)
    )

    # Strictly exclude day4 diagnostic and real-world eval domains so evaluation
    # measures genuine generalization to unseen domains.
    day4_path = ROOT / "docs/day4_benign_baseline.csv"
    if day4_path.exists():
        day4_domains = set(
            pd.read_csv(day4_path)["URL"].dropna().map(domain_key)
        )
        reserved_domains |= day4_domains

    if EVAL_PATH.exists():
        eval_df = pd.read_csv(EVAL_PATH)
        eval_benign_domains = set(
            eval_df.loc[eval_df["label"] == 0, "url"].map(domain_key)
        )
        reserved_domains |= eval_benign_domains

    phishing = train[train["label"] == 1][["url", "label"]].copy()
    phishing_domains = set(phishing["url"].map(domain_key))

    # 1. Transform all safe PhiUSIIL benign training domains into realistic URLs.
    orig_benign = train[train["label"] == 0].copy()
    orig_benign["domain"] = orig_benign["url"].map(domain_key)
    orig_benign = orig_benign[
        ~orig_benign["domain"].isin(reserved_domains | phishing_domains)
    ]
    orig_benign_domains = orig_benign["domain"].drop_duplicates().tolist()

    benign_urls = []
    # For each domain, generate one realistic debiased URL.
    for d in orig_benign_domains:
        benign_urls.append(format_benign_url(d, rng))

    # Add a small fraction of second variants (e.g., apex + path) so the same
    # domain can legitimately appear with or without www/path.
    extra_sample = rng.sample(
        orig_benign_domains, k=min(15000, len(orig_benign_domains))
    )
    for d in extra_sample:
        benign_urls.append(format_benign_url(d, rng))

    # 2. Add domain-disjoint Tranco benign domains (top 200k, clean ASCII only).
    tranco_path = DATA / "raw/tranco/top-1m.csv"
    tranco_added = 0
    if tranco_path.exists() and tranco_count > 0:
        tranco = pd.read_csv(
            tranco_path,
            header=None,
            names=["rank", "domain"],
            nrows=250000,
        )
        tranco["domain"] = tranco["domain"].astype(str).str.lower().str.strip()
        tranco = tranco[tranco["domain"].str.match(r"^[a-z0-9-]+\.[a-z]{2,10}$")]
        excluded = reserved_domains | phishing_domains | set(orig_benign_domains)
        tranco = tranco[~tranco["domain"].isin(excluded)].drop_duplicates("domain")
        # Exclude public suffixes / dynamic DNS / shared-hosting suffixes
        # (e.g. zapto.org, no-ip.biz, github.io, web.app) where extractor(d).domain is empty.
        tranco = tranco[
            tranco["domain"].map(lambda d: bool(extractor(d).domain and extractor(d).suffix))
        ]
        selected = tranco.sample(
            n=min(tranco_count, len(tranco)),
            random_state=RANDOM_STATE,
        )["domain"].tolist()
        for d in selected:
            benign_urls.append(format_benign_url(d, rng))
        tranco_added = len(selected)

    # 3. Note: we intentionally DO NOT add reserved official brand domains if
    # they appear in day4/eval so we keep our evaluation 100% honest & unseen!
    # Check count added (will be 0 for any domain in day4/eval).
    brand_added = 0
    for u in OFFICIAL_BRAND_BENIGN_URLS:
        d = domain_key(u)
        if d not in reserved_domains and d not in phishing_domains:
            benign_urls.append(u)
            brand_added += 1

    benign_df = pd.DataFrame({"url": benign_urls, "label": 0}).drop_duplicates("url")
    # Defensive post-generation filter in case any subdomain transform changed domain_key.
    benign_df = benign_df[
        ~benign_df["url"].map(domain_key).isin(reserved_domains | phishing_domains)
    ]

    combined = pd.concat([phishing, benign_df], ignore_index=True)

    # Remove conflicting labels and duplicates defensively.
    conflicts = combined.groupby("url")["label"].nunique()
    conflicts = set(conflicts[conflicts > 1].index)
    if conflicts:
        combined = combined[~combined["url"].isin(conflicts)]
    combined = combined.drop_duplicates("url").reset_index(drop=True)

    # Hard assertion: zero domain leakage into validation, test, or real-world eval.
    train_domains = set(combined["url"].map(domain_key))
    val_domains = set(validation["url"].map(domain_key))
    test_domains = set(test["url"].map(domain_key))
    assert train_domains.isdisjoint(val_domains), "Validation domain leakage!"
    assert train_domains.isdisjoint(test_domains), "Test domain leakage!"
    if EVAL_PATH.exists():
        eval_b = set(eval_df.loc[eval_df["label"] == 0, "url"].map(domain_key))
        benign_train_domains = set(benign_df["url"].map(domain_key))
        assert benign_train_domains.isdisjoint(eval_b), "Real-world eval benign leakage!"

    stats = {
        "phishing_rows": int(len(phishing)),
        "benign_rows": int(len(benign_df)),
        "orig_benign_domains": int(len(orig_benign_domains)),
        "tranco_benign_domains_added": int(tranco_added),
        "brand_urls_added": int(brand_added),
        "conflicting_urls_removed": int(len(conflicts)),
        "total_training_rows": int(len(combined)),
    }
    return combined, stats


def print_distribution_check(combined):
    for label, name in [(0, "benign"), (1, "phishing")]:
        g = combined[combined["label"] == label]["url"]
        p = [urlsplit(u) for u in g]
        n = len(g)
        print(
            f"  {name:8s} (n={n}): "
            f"https={sum(x.scheme == 'https' for x in p)/n*100:.1f}%  "
            f"www={sum((x.hostname or '').startswith('www.') for x in p)/n*100:.1f}%  "
            f"path={sum(len(x.path) > 1 for x in p)/n*100:.1f}%  "
            f"query={sum(len(x.query) > 0 for x in p)/n*100:.1f}%  "
            f"slash={sum(u.endswith('/') for u in g)/n*100:.1f}%",
            flush=True,
        )


def eval_metrics(probs, y, threshold):
    preds = (probs >= threshold).astype(int)
    return {
        "samples": int(len(y)),
        "accuracy": float(accuracy_score(y, preds)),
        "precision": float(precision_score(y, preds, zero_division=0)),
        "recall": float(recall_score(y, preds, zero_division=0)),
        "f1": float(f1_score(y, preds, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, probs)),
        "confusion_matrix": confusion_matrix(y, preds, labels=[0, 1]).tolist(),
    }


def main():
    start = time.perf_counter()

    # Ensure real-world eval CSV exists BEFORE building training data so all
    # eval domains are strictly excluded from training.
    from scripts.evaluate_realworld import build_realworld_eval

    build_realworld_eval()

    train = pd.read_csv(DATA / "processed/train.csv")
    validation = pd.read_csv(DATA / "processed/validation.csv")
    test = pd.read_csv(DATA / "processed/test.csv")

    artifact_path = MODELS / f"candidate_v{VERSION}.joblib"
    metrics_path = MODELS / f"candidate_v{VERSION}_metrics.json"
    if artifact_path.exists() or metrics_path.exists():
        raise FileExistsError(
            f"Candidate {VERSION} already exists; bump VERSION before retraining."
        )

    print("Building debiased training dataset...", flush=True)
    combined, data_stats = build_training_data(train, validation, test)
    print(json.dumps(data_stats, indent=2), flush=True)
    print("Training URL distributions (after debiasing):", flush=True)
    print_distribution_check(combined)

    print("\nExtracting v3 (47) features for train/val/test...", flush=True)
    X_train = extract_matrix(combined["url"])
    X_val = extract_matrix(validation["url"])
    X_test = extract_matrix(test["url"])

    assert X_train.shape[1] == 47
    assert not X_train.isna().any().any()

    features = X_train.columns.tolist()

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=24,
        min_samples_leaf=2,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    print("Training debiased Random Forest...", flush=True)
    model.fit(X_train, combined["label"])

    pos_idx = list(model.classes_).index(1)
    val_probs = model.predict_proba(X_val[features])[:, pos_idx]
    test_probs = model.predict_proba(X_test[features])[:, pos_idx]

    print("\nValidation threshold sweep:", flush=True)
    for thr in [0.50, 0.60, 0.70, 0.80, 0.85, 0.90]:
        vm = eval_metrics(val_probs, validation["label"].values, thr)
        print(
            f"  thr={thr:.2f}  F1={vm['f1']:.4f}  P={vm['precision']:.4f}  "
            f"R={vm['recall']:.4f}  CM={vm['confusion_matrix']}",
            flush=True,
        )

    threshold = DEFAULT_THRESHOLD
    val_metrics = eval_metrics(val_probs, validation["label"].values, threshold)
    test_metrics = eval_metrics(test_probs, test["label"].values, threshold)

    imp = sorted(zip(features, model.feature_importances_), key=lambda x: -x[1])
    print("\nTop 15 feature importances:", flush=True)
    for name, val in imp[:15]:
        print(f"  {val:.4f}  {name}", flush=True)

    artifact = {
        "model": model,
        "features": features,
        "threshold": threshold,
        "version": VERSION,
        "model_name": "debiased_random_forest",
        "feature_pipeline": "v3",
    }

    report = {
        "version": VERSION,
        "status": "candidate",
        "is_active": False,
        "selected_model": artifact["model_name"],
        "feature_count": len(features),
        "feature_pipeline": "v3",
        "threshold": threshold,
        "data_stats": data_stats,
        "validation": val_metrics,
        "held_out_test": test_metrics,
        "top_features": [
            {"feature": name, "importance": round(float(val), 4)}
            for name, val in imp[:15]
        ],
        "acceptance_target_f1": 0.92,
        "acceptance_target_met": test_metrics["f1"] >= 0.92,
        "sklearn_version": sklearn.__version__,
        "elapsed_seconds": round(time.perf_counter() - start, 2),
    }

    joblib.dump(artifact, artifact_path)
    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved inactive candidate: {artifact_path}", flush=True)
    print(f"Saved metrics:            {metrics_path}", flush=True)
    print("Active model unchanged.", flush=True)


if __name__ == "__main__":
    main()
