# Changelog

## v0.5.0 - 2026-12-08

### Added
- Release model with 47 URL features and threshold 0.90.
- Administrator authentication for the security console.
- Verified training sample collection.
- Retraining command with public feed file support.
- Candidate model registration and startup synchronization.
- Configurable browser extension API endpoint.
- Top flagged domains dashboard.
- Privacy-conscious warning URL display.

### Improved
- False-positive diagnostic results compared with the earlier model.
- Model pipeline compatibility.
- Browser warning reliability.
- Docker installation configuration.
- Model version management.
- Documentation and troubleshooting instructions.

### Verified
- Held-out F1 score: 99.11%.
- 96 automated backend tests passed.
- TypeScript validation passed.
- Five extension JavaScript files passed syntax checks.
- End-to-end report submission.
- Administrator training review.
- Model registry synchronization.

### Known limitations
- Significant false positives on the small benign diagnostic.
- Optional sandboxed webpage fetching not implemented.
- Independent real-world validation required.
- Browser interception does not cover every navigation mechanism.
- Nonempty public-feed retraining requires further verification.

## v0.4.0

- Brand lookalike features.
- Staff API authentication.
- Redis rate limiting.
- Candidate model training.
- Unified Docker Compose deployment.

## v0.3.0

- PostgreSQL prediction history.
- Administration console.
- Domain policy management.
- Staff reporting.
- Chromium browser extension.

## v0.2.0

- Advanced URL features.
- Random Forest model selection.
- SHAP explanations.
- Redis prediction caching.
- Domain policy overrides.

## v0.1.0

- Dataset preprocessing.
- Domain-separated dataset partitions.
- Baseline URL features.
- Initial classifier and evaluation.
