# PhishGuard AI - Day 1 Progress Report

Date: 02 December 2026
Version: 0.1.0

## Objective

Establish the project foundation, prepare datasets, implement
URL feature extraction, train a baseline phishing classifier
and verify the initial prediction service.

## Completed Work

1. Project structure and Python environment setup.
2. Dataset collection and inspection.
3. Duplicate removal and label normalization.
4. Registered-domain-separated dataset splitting.
5. Initial relational database schema design.
6. Implementation of 26 URL-derived features.
7. Baseline classifier training.
8. Validation performance evaluation.
9. FastAPI prediction endpoint implementation.
10. Automated testing.
11. Docker-based execution workflow.

## Dataset Summary

Original records: 235795
Cleaned records: 235370
Duplicates removed: 425
Unique registered domains: 197709

Training records: 168121
Validation records: 33625
Held-out test records: 33624

Registered-domain overlap checks: PASSED
Duplicate URL checks: PASSED
Dataset integrity checks: PASSED

## Model Performance

Algorithm: HistGradientBoostingClassifier
Feature count: 26
Accuracy: 99.6253%
Precision: 99.9579%
Recall: 99.1643%
F1 score: 99.5595%
ROC-AUC: 99.8127%

Total feature extraction and training workflow: 13.68 seconds.

All reported metrics are validation results.

## Testing

Total automated tests: 6
Passed: 6
Failed: 0
Warnings: 1
Execution time: 3.25 seconds

## Challenges and Resolutions

Challenge 1:
Windows Application Control blocked compiled SQLAlchemy
extensions.

Resolution:
Installed SQLAlchemy using its supported pure-Python
implementation.

Challenge 2:
Windows Application Control blocked compiled scikit-learn
extensions.

Resolution:
Used a Linux Docker environment for model training
and automated testing.

Challenge 3:
Docker Linux engine was initially unavailable.

Resolution:
Started Docker Desktop and successfully built and executed
the training container.

## Outstanding Work

- Model improvement and explainability.
- Held-out test evaluation.
- PostgreSQL connectivity and persistence.
- Allow-list and block-list enforcement.
- Browser extension implementation.
- Administrative console implementation.
- Feedback and retraining workflow.
- Security hardening and integration testing.

## Day 1 Outcome

The baseline model, feature pipeline and prediction API
were implemented and verified successfully.

The validation F1 score exceeds the target of 0.92.
Final acceptance against the held-out test dataset
has not yet been established.
