# PhishGuard AI — Model Card

This card tracks the evolution of PhishGuard AI's URL classifiers across the release model (`v0.5.0`) and the debiased candidate (`v0.7.0`), along with historical reference (`v0.2.0`).

---

## Model Overview

| Attribute | `v0.2.0` (legacy) | `v0.5.0` (release) | `v0.7.0` (debiased candidate) |
|---|---|---|---|
| Algorithm | Random Forest | Random Forest | Random Forest |
| Estimators / max depth / min leaf | 150 / 20 / 2 | 150 / 20 / 2 | 150 / 24 / 2 |
| Feature pipeline | `advanced` (42) | `v3` (47) | `v3` (47) |
| Default threshold | 0.50 | 0.90 | 0.50 |
| Training rows | 168,121 | 188,121 | 200,331 |
| Status | Archived | Release config | Inactive candidate |

---

## Feature Pipeline (`v3`, 47 features)

- **Lexical & structural (`url_features.py`, 26):** URL/hostname/path/query length, subdomain/TLD length, HTTPS flag, raw IP flag, digit/letter/special ratios, counts (`dot`, `hyphen`, `at`, `slash`, `question`, `equals`, `ampersand`, `percent`, encoded chars), entropy (URL, hostname), punycode, userinfo, path depth.
- **Advanced (`advanced_features.py`, 16):** registered domain length & entropy, hostname digit ratio & hyphen count, max hostname label length, suspicious keyword count, query parameter count, explicit & nonstandard port flags, fragment length, max repeated character length, hostname label count, path/query entropy, encoded ratio, non-ASCII count.
- **Brand lookalike (`brand_features.py`, 5):** Levenshtein minimum edit distance, max normalized similarity, lookalike flag (distance ≤ 1 after homoglyph normalization), embedded brand flag, official brand domain flag.

---

## Datasets & Leakage Controls

- **Primary dataset:** [UCI PhiUSIIL Phishing URL Dataset](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) (235,370 cleaned URLs; duplicates and conflicting labels removed).
- **Splits:** `StratifiedGroupKFold` grouped by registered domain (zero registered-domain overlap between train/validation/test):
  - `train.csv`: 168,121 (96,321 benign, 71,800 phishing)
  - `validation.csv`: 33,625
  - `test.csv`: 33,624
- **Auxiliary benign pool (`v0.7.0`):** 20,000 domain-disjoint domains from [Tranco Top-1M](https://tranco-list.eu/), excluding all validation/test/eval domains and public/dynamic-DNS suffixes (e.g., `zapto.org`, `no-ip.biz`, `servehttp.com`, `spdns.de`).
- **Real-world eval suite (`docs/realworld_eval.csv`):** 370 URLs (20 everyday benign, 10 plain HTTP benign, 300 unseen Tranco benign, 40 synthetic `.example` / RFC 5737 phishing URLs). Zero live malicious URLs.

---

## Identified Dataset Biases

### 1. Structural Formatting Shortcut (fixed in `v0.7.0`)
In `data/processed/train.csv`, benign and phishing distributions differed drastically:

| Structural property | Benign (n=96,321) | Phishing (n=71,800) |
|---|---:|---:|
| `https://` | **100.00%** | 47.09% |
| Starts with `www.` | **100.00%** | 42.47% |
| Contains path | **0.00%** | 28.06% |
| Contains query | **0.00%** | 6.32% |
| Trailing `/` | **0.00%** | 34.48% |

As a result, `v0.5.0`'s top 3 features were `is_https` (37.8%), `max_repeated_character_length` (14.9%, driven by `www`), and `subdomain_count` (9.2%), causing heavy false positives on normal URLs without `www.` or with paths/queries.

`debiased_retrain.py` rebalances benign training URLs to: `https` 93.0%, `www.` 42.0%, path 42.3%, query 12.0%, trailing `/` 28.5%. After debiasing, `max_repeated_character_length` importance fell from **14.9% → 2.7%**.

### 2. Official Brand Domain Inversion (open issue for `v0.8.0`)
In `train.csv`, `google.com` has **782 phishing rows** (`docs.google.com`: 526, `sites.google.com`: 179, `storage.cloud.google.com`: 51, open redirects) and **0 benign rows**. In a 20k training sample, `official_brand_domain == 1` occurred **235× more often in phishing than benign** (`235` vs `1`), causing `v0.7.0` to flag legitimate brand domains (`google.com`, `microsoft.com`, `amazon.com`, `github.com`, `paypal.com`, `linkedin.com`).

---

## Evaluation Comparison

| Metric | `v0.2.0` (`thr=0.50`) | `v0.5.0` (`thr=0.90`) | `v0.7.0` (`thr=0.50`) |
|---|---:|---:|---:|
| PhiUSIIL test F1 | 0.9976 | 0.9911 | 0.9412 |
| PhiUSIIL test Precision | 0.9997 | 1.0000 | 0.9588 |
| PhiUSIIL test Recall | 0.9955 | 0.9823 | 0.9242 |
| PhiUSIIL test ROC-AUC | 0.9986 | 0.9984 | 0.9854 |
| Phishing `https+path` recall (n=1,793) | — | 94.37% | 82.93% |
| Phishing `https+www+path` recall (n=181) | — | 52.49% | **68.51%** |
| Day 4 benign diagnostic FPR (n=20) | 80.0% (16/20) | 40.0% (8/20) | **15.0% (3/20)** |
| Everyday benign FPR (n=20) | — | 95.0% (19/20) | **40.0% (8/20)** |
| HTTP benign FPR (n=10) | — | 100.0% (10/10) | **30.0% (3/10)** |
| Tranco unseen benign FPR (n=300) | — | 75.3% (226/300) | **2.3% (7/300)** |
| Synthetic phishing recall (n=40) | — | 92.5% (37/40) | **97.5% (39/40)** |

Full JSON output is saved in [v0.7.0_comparison.json](v0.7.0_comparison.json).

---

## Explainability

`SHAP TreeExplainer` computes exact per-feature contributions to the phishing class probability, verifies additivity against `model.predict_proba`, and formats the top contributing factors into plain-English explanations.

---

## Limitations & Safety Notes

- URL-only screening cannot inspect rendered webpage content, DOM forms, or TLS certificates.
- Model scores are uncalibrated Random Forest probabilities.
- Domain policies (allowlist/blocklist) override model predictions.
- `joblib` artifacts are executable serialization formats; only load trusted, locally generated or verified model files.
- Real-world independent evaluation with live verified phishing feeds remains recommended before any production deployment.
