from pathlib import Path

path = Path("scripts/retrain.py")
source = path.read_text(encoding="utf-8-sig")

# Fix classification label types.

anchor = "    X_train = extract_matrix(combined, extract_v3_features)"

replacement = '''    for name, frame in [
        ("training", combined),
        ("validation", validation),
        ("test", test),
    ]:
        labels = pd.to_numeric(frame["label"], errors="raise")

        if not labels.isin([0, 1]).all():
            raise ValueError(f"Invalid labels in {name} dataset")

        frame["label"] = labels.astype("int64")

        print(f"{name}: {len(frame)} samples")
        print(f"Label dtype: {frame['label'].dtype}")
        print(frame["label"].value_counts().to_dict())

    X_train = extract_matrix(combined, extract_v3_features)'''

assert anchor in source, "Training anchor not found"

source = source.replace(anchor, replacement, 1)

# Implement threshold-aware evaluation.

source = source.replace(
    "from ml.training.train_baseline import evaluate",
    '''from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)


def evaluate(model, X, y, threshold):
    positive_index = list(model.classes_).index(1)
    probabilities = model.predict_proba(X)[:, positive_index]
    predictions = (probabilities >= threshold).astype(int)

    return {
        "samples": int(len(y)),
        "accuracy": float(accuracy_score(y, predictions)),
        "precision": float(precision_score(
            y, predictions, zero_division=0
        )),
        "recall": float(recall_score(
            y, predictions, zero_division=0
        )),
        "f1": float(f1_score(
            y, predictions, zero_division=0
        )),
        "roc_auc": float(roc_auc_score(y, probabilities)),
        "confusion_matrix": confusion_matrix(
            y, predictions, labels=[0, 1]
        ).tolist(),
    }
'''
)

path.write_text(source, encoding="utf-8")

print("Classification label validation implemented.")
print("Threshold-aware evaluation implemented.")
