# PhishGuard AI

An explainable AI-powered phishing URL detection system featuring a **FastAPI** prediction service, **Random Forest + SHAP** explanations, **Redis** caching & rate limiting, **PostgreSQL** history/policy storage, a **Next.js** admin console, and a **Chromium** browser extension.

![CI](https://github.com/mdsameer2782-code/phishguard-ai/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000.svg)

---

## Highlights

- **47 URL & brand-lookalike features** (`v3` pipeline): lexical, entropy, structural, punycode, suspicious keyword, and Levenshtein brand-impersonation features.
- **Explainable verdicts**: SHAP `TreeExplainer` converts per-feature contributions into plain-English risk reasons.
- **Domain-bias diagnosis & debiasing (`v0.7.0`)**: uncovered that PhiUSIIL's benign split consists of **100% `https://www.` with 0% paths/queries**, causing severe real-world false positives—then built a domain-disjoint evaluation suite and debiased retraining pipeline that cut unseen Tranco benign FPR from **75.3% → 2.3%** while raising synthetic phishing recall from **92.5% → 97.5%**.
- **Defense-in-depth backend**: API-key auth, admin-key isolation, Redis sliding-window rate limiting (hashed keys), Redis prediction caching (raw URLs never stored in cache), and PostgreSQL allowlist/blocklist policy overrides.
- **Full-stack product**: unpacked Chromium MV3 extension with link interception & warning pages + authenticated Next.js security console for history, policies, disputed-verdict reporting, and model registry inspection.
- **Human-in-the-loop retraining**: staff report disputed verdicts → admins verify & label → retraining script builds inactive, versioned candidates with conflict removal and domain-leakage assertions.

---

## Architecture

```mermaid
flowchart LR
    EXT["Chromium Extension (MV3)"] -->|"POST /api/v1/predict (X-API-Key)"| API["FastAPI Service"]
    ADMIN["Next.js Admin Console"] -->|"Authenticated Proxy (X-Admin-Key)"| API

    API --> POLICY["Domain Policies (Allow / Block)"]
    POLICY --> CACHE["Redis Cache & Rate Limiter"]
    CACHE --> ML["Random Forest (47 v3 features)"]
    ML --> SHAP["SHAP TreeExplainer"]
    API --> DB[("PostgreSQL")]

    RETRAIN["ml/training/debiased_retrain.py"] -->|"PhiUSIIL + Tranco + Reviewed Samples"| CAND["Inactive Candidate Model"]
    CAND --> EVAL["scripts/evaluate_realworld.py"]
```

---

## Model Evolution & Real-World Evaluation

The PhiUSIIL dataset benchmark alone hides a major distribution shift: **100%** of PhiUSIIL benign training URLs start with `https://www.` and **0%** contain paths, queries, or trailing slashes. To measure real-world behavior honestly, [evaluate_realworld.py](scripts/evaluate_realworld.py) evaluates models across both untouched PhiUSIIL `test.csv` and a domain-disjoint real-world suite ([realworld_eval.csv](docs/realworld_eval.csv), zero live malicious URLs):

| Metric | `v0.5.0` (release, `thr=0.90`) | `v0.7.0` (debiased candidate, `thr=0.50`) |
|---|---:|---:|
| **Tranco unseen benign FPR** (300 URLs) | 226/300 (75.3%) | **7/300 (2.3%)** |
| **Day 4 benign diagnostic FPR** (20 URLs) | 8/20 (40.0%) | **3/20 (15.0%)** |
| **Everyday benign FPR** (20 URLs) | 19/20 (95.0%) | **8/20 (40.0%)** |
| **HTTP benign FPR** (10 URLs) | 10/10 (100.0%) | **3/10 (30.0%)** |
| **Synthetic phishing recall** (40 `.example` URLs) | 37/40 (92.5%) | **39/40 (97.5%)** |
| **Phishing `https+www+path` recall** (181 URLs) | 52.5% | **68.5%** |
| **PhiUSIIL held-out test F1** (target ≥ 0.92) | 0.9911 | **0.9412** |
| **PhiUSIIL test ROC-AUC** | 0.9984 | **0.9854** |

> **Known finding in `v0.7.0`:** 10 of the 11 remaining benign false positives across Day 4 and everyday benign slices occur on official brand domains (`google.com`, `microsoft.com`, `amazon.com`, `github.com`, `paypal.com`, `linkedin.com`). In `train.csv`, `google.com` contains **782 abused phishing URLs** (mostly `docs.google.com`, `sites.google.com`, and `storage.cloud.google.com`) vs. **0 benign URLs**, causing `official_brand_domain` to appear 235× more frequently in phishing rows. See [MODEL_CARD.md](docs/MODEL_CARD.md) for details.

---

## Quick Start

### Prerequisites

- Docker Desktop with Docker Compose
- Python 3.11+ (for training/retraining or local scripts)
- Chromium-based browser (for loading the unpacked extension)
- Local ports `8000` (API) and `3000` (Admin Console)

### 1. Clone and configure

```powershell
git clone https://github.com/mdsameer2782-code/phishguard-ai.git
cd phishguard-ai
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder secrets (`POSTGRES_PASSWORD`, `PREDICTION_API_KEY`, `ADMIN_API_KEY`, `ADMIN_CONSOLE_PASSWORD`) with strong random values. Use a hex string for `POSTGRES_PASSWORD` and update `DATABASE_URL` to match.

### 2. Provide a model artifact

Trained `models/*.joblib` files and raw datasets are excluded from Git (see `.gitignore`). To generate a model locally:

1. Download the [UCI PhiUSIIL Phishing URL Dataset](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) into `data/raw/phiusiil/PhiUSIIL_Phishing_URL_Dataset.csv`.
2. Optionally download the [Tranco Top-1M list](https://tranco-list.eu/) into `data/raw/tranco/top-1m.csv` for debiased augmentation.
3. Run preprocessing and training:

```powershell
python -m scripts.preprocess_datasets
python -m ml.training.debiased_retrain
```

4. Compare against any other artifact on both PhiUSIIL and the domain-disjoint real-world suite:

```powershell
python -m scripts.evaluate_realworld candidate_v0.7.0.joblib --output docs/comparison.json
```

Update `MODEL_PATH` and `PHISHING_THRESHOLD` in `.env` to point at your selected registered model artifact.

### 3. Launch the stack

```powershell
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

- **API**: http://127.0.0.1:8000
- **Interactive OpenAPI Docs**: http://127.0.0.1:8000/docs
- **Admin Console**: http://127.0.0.1:3000 (username `admin`, password from `ADMIN_CONSOLE_PASSWORD`)

### 4. Load the browser extension

1. Open `chrome://extensions` and enable **Developer mode**.
2. Click **Load unpacked** and select `browser-extension/`.
3. Open extension **Options**, set API URL to `http://127.0.0.1:8000`, enter `PREDICTION_API_KEY`, and save.

---

## API Usage

### Predict URL

```http
POST /api/v1/predict
X-API-Key: <PREDICTION_API_KEY>
Content-Type: application/json

{"url": "https://example.com"}
```

Returns `verdict`, `phishing_score`, `threshold`, `model_version`, `decision_source` (`allowlist` | `blocklist` | `model`), plain-English `reasons`, SHAP `feature_contributions`, `cache_hit`, and `check_id`.

### Safe test URLs

- `https://example.com` (default allowlist fixture)
- `https://www.google.com/search?q=python`
- `https://blocked-phishing.example/login` (default blocklist fixture)

A local test page is available at [docs/browser-test/index.html](docs/browser-test/index.html).

---

## Testing

GitHub Actions CI (`.github/workflows/ci.yml`) runs automatically on every push and PR:

- **Backend & ML unit tests**: `pytest` on feature extraction, domain policies, cache isolation/privacy, rate limiting, and retraining feed validation (no external services required).
- **Admin Console**: `tsc --noEmit` and `eslint`.
- **Browser Extension**: `node --check` syntax validation on all 5 JS files + `manifest.json` validation.

To run the core checks locally:

```powershell
python -m pytest tests/unit/test_brand_features.py tests/unit/test_domain_policies.py tests/unit/test_retraining.py -q
```

---

## Repository Structure

```text
phishguard-ai/
├── backend/            # FastAPI service, auth, rate limiting, Redis cache, SHAP explanations, DB models
├── ml/
│   ├── features/       # Baseline, advanced, brand lookalike, and v3 (47-feature) extractors
│   └── training/       # Baseline, final, augmented, and debiased retraining pipelines
├── admin-console/      # Authenticated Next.js 16 + TypeScript + Tailwind security console
├── browser-extension/  # Chromium MV3 extension with link interception & warning pages
├── scripts/            # Preprocessing, real-world evaluation, retraining, and DB setup utilities
├── tests/              # Unit and integration tests
├── docs/               # Model card, reports, real-world eval suite, and comparison JSONs
├── models/             # Versioned metrics JSONs (*.joblib artifacts are gitignored)
├── .github/workflows/  # CI workflow
└── docker-compose.yml  # Postgres 17, Redis 7, FastAPI API, Next.js console
```

---

## Known Limitations

- URL-only analysis does not inspect rendered webpage content or perform sandboxed fetching.
- Official brand domains abused for free hosting/forms (`docs.google.com`, `sites.google.com`, `storage.cloud.google.com`) create class imbalance in PhiUSIIL (see [MODEL_CARD.md](docs/MODEL_CARD.md)).
- Browser interception covers supported ordinary link clicks; direct navigation and some scripted redirects may contact destinations before warning.
- Model scores are uncalibrated Random Forest probabilities, not guaranteed safety probabilities.
- Nonempty external phishing-feed retraining requires further end-to-end validation.
- Assessment/portfolio project—not production-certified security software.

---

## License

Released under the [MIT License](LICENSE).

## Author

**Mohammad Sameer** — [GitHub](https://github.com/mdsameer2782-code)
