from pathlib import Path
import json
import re

for path in Path("admin-console/src").rglob("*.tsx"):
    source = path.read_text(encoding="utf-8-sig")

    if "0.3.0" in source:
        source = source.replace("0.3.0", "0.5.0")
        path.write_text(source, encoding="utf-8")
        print("Updated:", path)

path = Path(".env.example")
source = path.read_text(encoding="utf-8-sig")

source = re.sub(
    r"(?m)^MODEL_PATH=.*$",
    "MODEL_PATH=models/release_v0.5.0.joblib",
    source,
)

source = re.sub(
    r"(?m)^PHISHING_THRESHOLD=.*$",
    "PHISHING_THRESHOLD=0.90",
    source,
)

path.write_text(source, encoding="utf-8")

print("Release configuration updated.")
