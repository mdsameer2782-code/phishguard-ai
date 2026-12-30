# PhishGuard AI - Model Card

## Model Details

Version: 0.2.0
Algorithm: Random Forest Classifier
Estimators: 150
Maximum depth: 20
Minimum samples per leaf: 2
Features: 42
Random state: 42
Threshold: 0.5

## Dataset

Source: UCI PhiUSIIL Phishing URL Dataset
Cleaned records: 235370

Training: 168121
Validation: 33625
Held-out testing: 33624

Registered-domain overlap between splits: None reported

## Held-out Performance

Accuracy: 0.9979478943611706
Precision: 0.999720260158053
Recall: 0.9954735376044568
F1: 0.99759237935727
ROC-AUC: 0.9986268008825041

Confusion matrix:
[[19260, 4], [65, 14295]]

## Explainability

SHAP TreeExplainer provides class-specific feature
contributions converted into plain-English reasons.

## Intended Use

Phishing URL risk screening and browser warnings.

## Limitations

- URL-based analysis cannot inspect actual website content.
- Dataset collection patterns may influence performance.
- Newly emerging phishing techniques may reduce accuracy.
- Model scores are not calibrated probabilities.
- HTTPS alone does not establish website safety.
- Domain policies can override model predictions.
- Only trusted model artifacts should be loaded.
