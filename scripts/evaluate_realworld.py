import json
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.features.advanced_features import extract_advanced_features
from ml.features.features_v3 import extract_v3_features
from ml.features.url_features import extract_features, extractor

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MODELS = ROOT / "models"
EVAL_PATH = ROOT / "docs/realworld_eval.csv"

PIPELINES = {
    "baseline": extract_features,
    "advanced": extract_advanced_features,
    "v3": extract_v3_features,
}

# Fixed out-of-distribution everyday benign URLs (never used in training).
EVERYDAY_BENIGN_URLS = [
    "https://github.com/fastapi/fastapi",
    "https://github.com/tiangolo/fastapi/issues/1234",
    "https://docs.python.org/3/tutorial/index.html",
    "https://pypi.org/project/scikit-learn/",
    "https://news.ycombinator.com/item?id=12345678",
    "https://en.wikipedia.org/wiki/Phishing",
    "https://stackoverflow.com/questions/12345/how-to-parse-url",
    "https://developer.mozilla.org/en-US/docs/Web/HTTP",
    "https://www.bbc.com/news/technology",
    "https://medium.com/@author/understanding-ml-123abc",
    "https://stripe.com/docs/api/charges",
    "https://aws.amazon.com/s3/pricing/",
    "https://cloud.google.com/docs",
    "https://learn.microsoft.com/en-us/python/",
    "https://accounts.google.com/signin",
    "https://login.microsoftonline.com/",
    "https://github.com/login",
    "https://www.paypal.com/signin",
    "https://www.amazon.com/dp/B09G9FPHY6",
    "https://huggingface.co/models?pipeline_tag=text-classification",
]

# Fixed realistic HTTP benign URLs (captive/legacy/docs/plain HTTP).
HTTP_BENIGN_URLS = [
    "http://example.com",
    "http://example.org/about",
    "http://neverssl.com/",
    "http://info.cern.ch/hypertext/WWW/TheProject.html",
    "http://httpbin.org/get",
    "http://www.rfc-editor.org/rfc/rfc3986",
    "http://archive.ubuntu.com/ubuntu/",
    "http://ftp.debian.org/debian/",
    "http://docs.example.net/guide",
    "http://blog.example.org/2026/release-notes",
]

# Synthetic phishing URL patterns using reserved .example domains and RFC 5737 IPs.
# Never uses live malicious URLs.
SYNTHETIC_PHISHING_URLS = [
    # Brand lookalikes (HTTP & HTTPS)
    "https://paypa1-verify.example/login",
    "http://paypa1-verify.example/signin",
    "https://gooogle-security.example/account/verify",
    "https://app1e-id-check.example/update?session=938421",
    "https://amaz0n-billing.example/confirm-payment",
    "https://micros0ft-login.example/auth/reset",
    "https://faceb00k-recovery.example/password/reset",
    "https://netf1ix-suspended.example/billing/update",
    "https://1nkedin-alert.example/verify-account",
    "https://dr0pbox-share.example/doc/login.php",
    "https://0utlook-webmail.example/owa/auth.php",
    "https://githb-security.example/tokens/verify",
    "https://ad0be-cloud-doc.example/signin.html",
    "https://0penai-billing.example/payment/confirm",
    "https://yah00-mail-check.example/recover?id=88123",
    # Brand in subdomain
    "https://paypal.com.account-verify.example/login",
    "https://google.com.security-alert-2026.example/signin",
    "https://login.microsoft.com.auth-check.example/",
    "https://appleid.apple.com.recover-device.example/unlock",
    "https://www.amazon.com.order-refund.example/confirm",
    "https://github.com.sso-verify.example/session/new",
    # IP-address phishing
    "http://192.0.2.10/login",
    "https://198.51.100.5/verify?account=12345",
    "http://203.0.113.42:8080/bank/signin.php",
    "https://192.0.2.99/secure/wallet/confirm",
    # Punycode / encoded / high-entropy / suspicious paths
    "http://xn--pple-43d.example/signin",
    "https://xn--pypal-4ve.example/account/verify",
    "https://account-check-83920.example/a8f9c2e1/reset%20password",
    "https://secure-wallet-update.example/confirm-password?id=49281&token=ab92f3",
    "https://www.verify-billing-99421.example/portal/login.php?ref=email",
    "https://x9f2k1m8q4z7-auth.example/webscr?cmd=_login-submit&id=77412",
    "http://login-portal-44812.example/update/card?num=1&cvv=2",
    "https://8eadaeea-aca0-43ad-b93e.example/auth/signin.php",
    "https://metasupport100293854791.example/verify",
    "https://office365-login-22e3b.example/index.php",
    "http://track-id-3392-secure.example/package/confirm-address",
    "https://claim-reward-883921.example/wallet/connect?chain=eth",
    "https://crypto-airdrop-2026-verify.example/seed/recover",
    "http://hr-payroll-update-9281.example/login.html?redirect=%2Fhome",
    "https://tax-refund-portal-4410.example/verify/bank-account",
]

TRANCO_EVAL_TEMPLATES = [
    "",
    "/",
    "/about",
    "/docs/getting-started",
    "/search?q=climate+science&page=2",
    "/articles/2026/technology-overview",
    "/products/wireless-headphones",
    "/help/faq",
    "/en-us/",
    "/blog/engineering/release-notes",
    "/wiki/Distributed_systems",
    "/pricing/",
    "/news/world",
    "/careers/software-engineer",
    "/contact",
]

TRANCO_SUBDOMAINS = [
    "",
    "www.",
    "docs.",
    "blog.",
    "en.",
    "support.",
]


def domain_key(url):
    host = urlsplit(url).hostname or ""
    domain = extractor(host)
    if domain.domain and domain.suffix:
        return f"{domain.domain}.{domain.suffix}"
    return host.lower().rstrip(".")


def build_realworld_eval(tranco_eval_count=300, seed=2026):
    """Build or load the fixed real-world evaluation CSV (domain-disjoint from PhiUSIIL)."""
    if EVAL_PATH.exists():
        return pd.read_csv(EVAL_PATH)

    train = pd.read_csv(DATA / "processed/train.csv", usecols=["url"])
    val = pd.read_csv(DATA / "processed/validation.csv", usecols=["url"])
    test = pd.read_csv(DATA / "processed/test.csv", usecols=["url"])
    day4 = pd.read_csv(ROOT / "docs/day4_benign_baseline.csv", usecols=["URL"])

    phiusiil_domains = set(
        pd.concat([train["url"], val["url"], test["url"]]).map(domain_key)
    )
    day4_domains = set(day4["URL"].dropna().map(domain_key))
    everyday_domains = set(pd.Series(EVERYDAY_BENIGN_URLS).map(domain_key))
    http_domains = set(pd.Series(HTTP_BENIGN_URLS).map(domain_key))
    reserved = phiusiil_domains | day4_domains | everyday_domains | http_domains

    # Reserve Tranco slice from ranks 1000..15000 (disjoint from training slice ranks 100..200000
    # via explicit domain exclusion in debiased_retrain.py, which reads EVAL_PATH!).
    tranco = pd.read_csv(
        DATA / "raw/tranco/top-1m.csv",
        header=None,
        names=["rank", "domain"],
    )
    pool = tranco[(tranco["rank"] >= 500) & (tranco["rank"] <= 20000)].copy()
    pool["domain"] = pool["domain"].astype(str).str.lower().str.strip()
    pool = pool[pool["domain"].str.match(r"^[a-z0-9-]+\.[a-z]{2,10}$")]
    pool = pool[~pool["domain"].isin(reserved)].drop_duplicates("domain")

    sampled = pool.sample(n=tranco_eval_count, random_state=seed)["domain"].tolist()

    rows = []
    for u in EVERYDAY_BENIGN_URLS:
        rows.append({"url": u, "label": 0, "slice": "everyday_benign"})
    for u in HTTP_BENIGN_URLS:
        rows.append({"url": u, "label": 0, "slice": "http_benign"})
    for idx, d in enumerate(sampled):
        sub = TRANCO_SUBDOMAINS[idx % len(TRANCO_SUBDOMAINS)]
        path = TRANCO_EVAL_TEMPLATES[idx % len(TRANCO_EVAL_TEMPLATES)]
        rows.append({
            "url": f"https://{sub}{d}{path}",
            "label": 0,
            "slice": "tranco_unseen_benign",
        })
    for u in SYNTHETIC_PHISHING_URLS:
        rows.append({"url": u, "label": 1, "slice": "synthetic_phishing"})

    df = pd.DataFrame(rows)
    EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(EVAL_PATH, index=False)
    print(f"Saved real-world eval suite to {EVAL_PATH} ({len(df)} rows)")
    return df


def score_urls(model, features, pipeline, urls):
    X = pd.DataFrame([pipeline(u) for u in urls])[features]
    pos_idx = list(model.classes_).index(1)
    return model.predict_proba(X)[:, pos_idx]


def evaluate_artifact(artifact_path, eval_df, test_df, day4_urls, threshold_override=None):
    artifact = joblib.load(artifact_path)
    model = artifact["model"]
    features = artifact["features"]
    pipeline_name = artifact.get("feature_pipeline", "advanced")
    pipeline = PIPELINES[pipeline_name]
    threshold = float(
        threshold_override if threshold_override is not None else artifact["threshold"]
    )

    report = {
        "artifact": Path(artifact_path).name,
        "version": artifact["version"],
        "threshold": threshold,
        "feature_count": len(features),
        "pipeline": pipeline_name,
    }

    # 1. PhiUSIIL test.csv (overall + hard slices)
    test_scores = score_urls(model, features, pipeline, test_df["url"])
    test_preds = (test_scores >= threshold).astype(int)
    y_test = test_df["label"].values
    report["phiusiil_test"] = {
        "samples": int(len(y_test)),
        "accuracy": float(accuracy_score(y_test, test_preds)),
        "precision": float(precision_score(y_test, test_preds, zero_division=0)),
        "recall": float(recall_score(y_test, test_preds, zero_division=0)),
        "f1": float(f1_score(y_test, test_preds, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, test_scores)),
        "confusion_matrix": confusion_matrix(y_test, test_preds, labels=[0, 1]).tolist(),
    }

    parsed_test = test_df["url"].map(urlsplit)
    is_https = parsed_test.map(lambda p: p.scheme == "https")
    is_www = parsed_test.map(lambda p: (p.hostname or "").startswith("www."))
    has_path = parsed_test.map(lambda p: len(p.path) > 1)
    ph_https_path = (test_df["label"] == 1) & is_https & has_path
    ph_https_www_path = ph_https_path & is_www
    report["phiusiil_hard_slices"] = {
        "phishing_https_path_count": int(ph_https_path.sum()),
        "phishing_https_path_recall": float(test_preds[ph_https_path].mean()),
        "phishing_https_www_path_count": int(ph_https_www_path.sum()),
        "phishing_https_www_path_recall": float(test_preds[ph_https_www_path].mean()),
    }

    # 2. Day 4 benign diagnostic
    day4_scores = score_urls(model, features, pipeline, day4_urls)
    day4_fps = int((day4_scores >= threshold).sum())
    report["day4_benign_diagnostic"] = {
        "samples": int(len(day4_urls)),
        "false_positives": day4_fps,
        "fpr": float(day4_fps / len(day4_urls)),
        "flagged_urls": [u for u, s in zip(day4_urls, day4_scores) if s >= threshold],
    }

    # 3. Real-world eval slices
    eval_scores = score_urls(model, features, pipeline, eval_df["url"])
    eval_preds = (eval_scores >= threshold).astype(int)
    slices = {}
    for slice_name, grp in eval_df.groupby("slice"):
        idx = grp.index.values
        y_s = grp["label"].values
        p_s = eval_preds[idx]
        if (y_s == 0).all():
            fp = int(p_s.sum())
            slices[slice_name] = {
                "samples": int(len(y_s)),
                "false_positives": fp,
                "fpr": float(fp / len(y_s)),
                "flagged_urls": [
                    eval_df.loc[i, "url"] for i in idx if eval_preds[i] == 1
                ][:10],
            }
        else:
            tp = int(p_s.sum())
            slices[slice_name] = {
                "samples": int(len(y_s)),
                "true_positives": tp,
                "recall": float(tp / len(y_s)),
                "missed_urls": [
                    eval_df.loc[i, "url"] for i in idx if eval_preds[i] == 0
                ][:10],
            }
    report["realworld_eval"] = slices

    # 4. Top 10 feature importances
    imp = sorted(zip(features, model.feature_importances_), key=lambda x: -x[1])
    report["top_features"] = [
        {"feature": name, "importance": round(float(val), 4)} for name, val in imp[:10]
    ]

    return report


def print_report(r):
    print(f"\n=== {r['artifact']} (v{r['version']}, thr={r['threshold']}) ===")
    pt = r["phiusiil_test"]
    print(
        f"  PhiUSIIL test:      F1={pt['f1']:.4f}  P={pt['precision']:.4f}  "
        f"R={pt['recall']:.4f}  AUC={pt['roc_auc']:.4f}  CM={pt['confusion_matrix']}"
    )
    hs = r["phiusiil_hard_slices"]
    print(
        f"  Phish https+path:   R={hs['phishing_https_path_recall']:.4f} (n={hs['phishing_https_path_count']}) | "
        f"https+www+path: R={hs['phishing_https_www_path_recall']:.4f} (n={hs['phishing_https_www_path_count']})"
    )
    d4 = r["day4_benign_diagnostic"]
    print(
        f"  Day4 benign (20):   FP={d4['false_positives']}/{d4['samples']} ({d4['fpr']*100:.1f}%)"
    )
    rw = r["realworld_eval"]
    for name in ("everyday_benign", "http_benign", "tranco_unseen_benign"):
        if name in rw:
            s = rw[name]
            print(f"  {name:20s}FP={s['false_positives']}/{s['samples']} ({s['fpr']*100:.1f}%)")
    if "synthetic_phishing" in rw:
        s = rw["synthetic_phishing"]
        print(f"  synthetic_phishing  TP={s['true_positives']}/{s['samples']} ({s['recall']*100:.1f}% recall)")
    top5 = ", ".join(f"{f['feature']}={f['importance']:.3f}" for f in r["top_features"][:5])
    print(f"  Top 5 features:     {top5}")


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "artifacts",
        nargs="+",
        help="Model filenames under models/ or full paths",
    )
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    eval_df = build_realworld_eval()
    test_df = pd.read_csv(DATA / "processed/test.csv")
    day4_urls = pd.read_csv(ROOT / "docs/day4_benign_baseline.csv")["URL"].dropna().unique()

    reports = []
    for art in args.artifacts:
        path = Path(art)
        if not path.is_file():
            path = MODELS / art
        r = evaluate_artifact(path, eval_df, test_df, day4_urls, args.threshold)
        print_report(r)
        reports.append(r)

    if args.output:
        Path(args.output).write_text(json.dumps(reports, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
