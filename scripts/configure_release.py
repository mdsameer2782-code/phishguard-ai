from pathlib import Path
import re

path = Path(".env")
source = path.read_text(encoding="utf-8-sig")

updates = {
    "MODEL_PATH": "models/release_v0.5.0.joblib",
    "PHISHING_THRESHOLD": "0.90",
}

for key, value in updates.items():
    pattern = rf"(?m)^{key}=.*$"

    if re.search(pattern, source):
        source = re.sub(pattern, f"{key}={value}", source)
    else:
        source += f"\n{key}={value}\n"

path.write_text(source, encoding="utf-8")

print("Release model deployment configured.")
