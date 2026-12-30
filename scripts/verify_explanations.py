import json

import pandas as pd

from backend.app.services.explanation_service import (
    explain_prediction,
)

df = pd.read_csv("data/processed/test.csv")

samples = df[df["label"] == 1].head(10)

detected = 0

for index, url in enumerate(samples["url"], start=1):
    result = explain_prediction(url)

    print(json.dumps({
        "sample": index,
        "actual_label": "phishing",
        "verdict": result["verdict"],
        "phishing_score": result["phishing_score"],
        "reasons": result["reasons"],
    }, indent=4))

    if result["verdict"] == "phishing":
        detected += 1
        assert len(result["reasons"]) >= 2

print(f"Detected phishing samples: {detected}/10")

assert detected > 0
