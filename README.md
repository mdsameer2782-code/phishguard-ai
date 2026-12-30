# PhishGuard AI v0.5.0

An explainable AI-powered phishing URL detection product with
a REST API, Chromium browser extension and security administration
console.

Developed for the Cehpoint AI Engineering Internship assessment.

## Features

- Random Forest classifier with 47 URL-based features.
- SHAP-based human-readable prediction explanations.
- Brand lookalike detection using edit distance.
- API key authentication and Redis rate limiting.
- Redis prediction caching.
- PostgreSQL prediction history and feedback storage.
- Administrator-managed domain allowlists and blocklists.
- Chromium extension with link interception and warning pages.
- Authenticated administration console.
- Staff reporting and verified training sample collection.
- Versioned model retraining and controlled activation.
- Docker Compose installation.

## Model Performance

| Metric | Result |
|---|---:|
| Training samples | 188,121 |
| Validation samples | 33,625 |
| Test samples | 33,624 |
| URL features | 47 |
| Decision threshold | 0.90 |
| Test accuracy | 99.24% |
| Test precision | 100.00% |
| Test recall | 98.23% |
| Test F1 score | 99.11% |
| ROC AUC | 99.84% |
| Required F1 score | 92.00% |

The model exceeds the required dataset benchmark.
These results do not establish equivalent real-world performance.

## Architecture

Chromium Extension
    -> FastAPI Prediction Service
        -> Domain Policy Overrides
        -> Redis Cache
        -> Random Forest Classifier
        -> SHAP Explanations
        -> PostgreSQL

Admin Console
    -> Authenticated Next.js Proxy
        -> FastAPI Administration API
        -> PostgreSQL

Retraining Command
    -> Original Training Dataset
    -> Reviewed Administrator Samples
    -> Public Phishing Feed Files
    -> Inactive Candidate Model
    -> Evaluation Metrics

## Prerequisites

- Docker Desktop with Docker Compose.
- Chromium-based browser such as Google Chrome.
- Internet access for the initial Docker image build.
- Python 3 for the optional local test page and utility scripts.
- Available local ports 8000 and 3000.

## Installation

Extract the release ZIP and open PowerShell in the project directory.

Create the environment configuration:

    Copy-Item .env.example .env

Open the configuration:

    notepad .env

Replace the placeholder values for:

- POSTGRES_PASSWORD
- PREDICTION_API_KEY
- ADMIN_API_KEY
- ADMIN_CONSOLE_PASSWORD

Use different, strong random secrets for each setting.

Use a hexadecimal PostgreSQL password to avoid connection-string
encoding problems. Update DATABASE_URL with the same password.

Keep the release model configuration:

    MODEL_PATH=models/release_v0.5.0.joblib
    PHISHING_THRESHOLD=0.90

Start the application:

    docker compose up -d --build

Check container status:

    docker compose ps

Verify the API:

    Invoke-RestMethod http://127.0.0.1:8000/health

The database, initial policies and model registry are initialized
during API startup.

## Application URLs

- API: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health
- Admin console: http://127.0.0.1:3000

An optional development verification override uses ports
8002 and 3002 instead.

## Browser Extension Installation

1. Open chrome://extensions.
2. Enable Developer mode.
3. Select Load unpacked.
4. Select the browser-extension directory.
5. Open the extension options.
6. Configure the API URL as http://127.0.0.1:8000.
7. Enter the configured PREDICTION_API_KEY.
8. Save the configuration.

For the verification deployment, use port 8002 instead.

The extension is distributed as unpacked Chromium extension source.

## Using the Product

Open a supported HTTP or HTTPS link.

The extension checks supported link clicks and displays a warning
when a URL is classified as phishing or matches a blocklist entry.

Warning pages display the domain, decision source and explanations.

Use Return to safety to leave the warning page.

Use Report incorrect detection to submit a disputed verdict.

## Safe Demonstration URLs

- https://example.com
- https://www.google.com/search?q=python
- https://blocked-phishing.example/login

The blocked .example domain is a reserved synthetic test fixture.
Do not visit live phishing websites for demonstration purposes.

A local browser test page is available in docs/browser-test.

## API Usage

The prediction endpoint is:

    POST /api/v1/predict

Required request header:

    X-API-Key: configured staff API key

Example JSON request:

    {"url": "https://example.com"}

Responses include the verdict, decision source, explanations,
model version where applicable and prediction check identifier.

Administrative endpoints require X-Admin-Key.

See the interactive API documentation for endpoint schemas.

## Administration Console

Open http://127.0.0.1:3000.

Username: admin

Password: the configured ADMIN_CONSOLE_PASSWORD.

Available sections:

- Dashboard and top flagged domains.
- Prediction history.
- Domain policy management.
- Staff reports.
- Model metrics and version information.

Administrator credentials are separate from the staff API key.

The console is intended for local use. Remote deployment requires
HTTPS and additional production access controls.

## Training Review Workflow

Staff can report disputed predictions.

Administrators can independently verify a reported URL and select
Review for training.

Labels:

- 0: Benign.
- 1: Phishing.

A verification note is required.

Reports are not automatically treated as training labels.
Do not submit confidential URLs, credentials, private identifiers
or synthetic demonstration fixtures as real training data.

## Retraining

The original processed datasets are included in data/processed.

The retraining command supports reviewed database samples and
local public phishing feed files.

Public feed files must contain one verified phishing URL per line.

From PowerShell, with Docker services running:

    docker compose run --rm --no-deps -v "${PWD}:/app" -v "${PWD}/models:/app/models" api python -m scripts.retrain --version 0.7.0

To include a locally downloaded feed, add:

    --feed data/feeds/phishing_urls.txt

Use a new model version for each training run.

The command removes conflicting labels, filters evaluation-domain
overlap and saves a candidate artifact and evaluation metrics.

Candidates are not automatically activated.

The v0.6.0 retraining execution completed successfully using the
existing training dataset. Feed parsing and administrator sample
storage were tested separately.

## Model Activation and Rollback

The release uses model v0.5.0.

Previous registered artifacts are preserved.

To switch to an existing registered model, stop the API, update
MODEL_PATH and PHISHING_THRESHOLD in .env, then recreate the API:

    docker compose stop api
    docker compose up -d --force-recreate api

Startup synchronization checks the registered model version,
threshold and minimum benchmark F1 score.

Verify the model registry and API health after switching.

Newly trained candidates must be reviewed and registered before
deployment.

Only load trusted model artifacts. Joblib artifacts are executable
serialization formats.

## Testing

The final regression suite recorded:

- 96 backend tests passed.
- Zero failed tests.
- TypeScript compilation passed.
- All five extension JavaScript files passed syntax validation.
- Browser warning and report submission verified.
- Administrator training review verified.
- Docker deployment and model synchronization verified.

The backend regression suite used the original v0.2.0 model for
compatibility with existing test expectations. The v0.5.0 release
model was evaluated separately.

Test evidence is available in docs/.

## Dataset

The classifier uses the PhiUSIIL Phishing URL dataset from
the UCI Machine Learning Repository.

https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset

URL duplicates and conflicting labels were removed.

Training, validation and test partitions were separated by
registered domain.

Synthetic benign URL paths were added to the training partition
to reduce dataset bias.

Raw dataset archives are excluded from the release.

## Known Limitations

- URL-only classification cannot inspect webpage content.
- Optional sandboxed webpage fetching is not implemented.
- A small diagnostic containing 20 presumed benign URLs produced
  eight false positives at the release threshold.
- The resulting 40% diagnostic false-positive rate is a significant
  limitation despite strong dataset benchmark results.
- Independent real-world validation remains necessary.
- The existing test partition was reused during model development.
- Model scores are estimates, not guaranteed probabilities of safety.
- Browser interception covers supported ordinary link clicks.
- Direct navigation and unsupported navigation mechanisms may
  initiate requests before a warning is displayed.
- Browser warnings do not guarantee that a destination was never
  contacted.
- Actual public-feed retraining with nonempty feed inputs has not
  been verified end to end.
- The API receives full URLs for classification. Stored prediction
  history is reduced to the URL origin.
- The product is an assessment release, not a production-certified
  security system.

## Troubleshooting

Docker unavailable:
Start Docker Desktop and wait for the engine.

API unavailable:
Check docker compose ps and docker compose logs api.

Admin authentication failure:
Check ADMIN_CONSOLE_PASSWORD and restart the console after changes.

Extension cannot connect:
Check the configured API URL, staff API key and API health.

Port conflict:
Stop conflicting development services or use the verification
Compose override.

Model startup failure:
Check MODEL_PATH, registered model version and artifact availability.

## Uninstallation

Remove the extension from chrome://extensions.

Stop the application:

    docker compose down

To permanently delete application database volumes as well:

    docker compose down -v

Warning: the second command permanently removes stored application
data for this Compose project.

## Author

Mohammad Sameer

AI Engineering Internship Assessment - Cehpoint
December 2026
