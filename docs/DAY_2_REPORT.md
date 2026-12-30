# PhishGuard AI - Day 2 Report

Date: 3 December 2026
Version: 0.2.0

## Objective

Complete final model training, held-out evaluation,
explainable predictions, domain policy overrides and caching.

## Completed Implementation

- Extended URL feature engineering from 26 to 42 features.
- Compared three model configurations using validation F1.
- Selected Random Forest as the final model.
- Evaluated the selected model on the held-out test dataset.
- Implemented SHAP-based feature contributions.
- Converted contributions into plain-English explanations.
- Implemented allow-list and block-list domain overrides.
- Implemented Redis caching with expiration and invalidation.
- Integrated all components into the FastAPI prediction endpoint.
- Added unit, regression and API integration tests.

## Model Evaluation

Selected model: Advanced Random Forest
Training samples: 168121
Validation samples: 33625
Held-out test samples: 33624
Features: 42
Decision threshold: 0.5

Validation F1: 99.7277%

Held-out metrics:
- Accuracy: 99.7948%
- Precision: 99.9720%
- Recall: 99.5474%
- F1 score: 99.7592%
- ROC-AUC: 99.8627%

Confusion matrix:
- True negatives: 19260
- False positives: 4
- False negatives: 65
- True positives: 14295

Required F1 score: 92%
Acceptance target achieved: Yes

## Explainability

SHAP TreeExplainer calculates feature contributions
for the phishing class. Contributions are converted
into readable reasons based on their direction.

## Domain Policies

Allow-list and block-list checks occur before cache
lookup and model inference. Allow-list entries take
priority when policies conflict.

## Caching

Redis caching uses hashed URL keys, model version
isolation, a one-hour TTL and explicit invalidation.
The service falls back to inference if Redis is unavailable.

## Testing

Total automated tests: 58
Passed: 58
Failed: 0
Warnings: 1
Execution time: 5.41 seconds

The warning concerns Starlette TestClient dependency
deprecation and does not prevent successful execution.

## Challenges and Solutions

Direct script execution caused a Python package import
error. Running the explanation verification script as
a module resolved the issue.

## Limitations

High held-out performance does not guarantee equivalent
real-world phishing detection accuracy.

Model scores are not calibrated probabilities.
The service analyses URL characteristics without
visiting websites.

Domain policies currently use a JSON configuration.
Production authentication, database persistence and
admin-managed policies remain future work.

## Next Day

Develop the browser extension and admin console,
connect them to the prediction API and implement
prediction history and policy management.
