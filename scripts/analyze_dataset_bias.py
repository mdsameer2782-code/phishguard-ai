import json
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    ROOT / "data/processed/train.csv"
)

df["url_length"] = df["url"].str.len()

df["path_length"] = df["url"].map(
    lambda url: len(urlsplit(url).path)
)

df["query_length"] = df["url"].map(
    lambda url: len(urlsplit(url).query)
)

df["has_query"] = df["query_length"] > 0
df["has_path"] = df["path_length"] > 1

report = {}

for label, name in [(0, "benign"), (1, "phishing")]:
    group = df[df["label"] == label]

    report[name] = {
        "samples": len(group),
        "mean_url_length": round(
            group["url_length"].mean(), 2
        ),
        "median_url_length": float(
            group["url_length"].median()
        ),
        "mean_path_length": round(
            group["path_length"].mean(), 2
        ),
        "mean_query_length": round(
            group["query_length"].mean(), 2
        ),
        "urls_with_paths_percent": round(
            group["has_path"].mean() * 100, 2
        ),
        "urls_with_queries_percent": round(
            group["has_query"].mean() * 100, 2
        ),
    }

print(json.dumps(report, indent=4))

output = ROOT / "docs/day4_dataset_bias.json"

output.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8",
)

print("Dataset analysis completed.")
