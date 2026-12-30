import json

from backend.app.services.explanation_service import (
    load_artifact,
    explain_prediction,
)

artifact = load_artifact()

assert artifact["version"] == "0.4.0"
assert len(artifact["features"]) == 47

print("Model version:", artifact["version"])
print("Feature count:", len(artifact["features"]))
print("Saved threshold:", artifact["threshold"])

urls = [
    "https://www.google.com/search?q=python",
    "https://github.com/search?q=fastapi",
    "https://docs.python.org/3/library/urllib.parse.html",
    "https://gooogle.example/login",
    "https://paypal-security.example/verify",
]

for url in urls:
    result = explain_prediction(url)

    assert result["model_version"] == "0.4.0"
    assert 0 <= result["phishing_score"] <= 1
    assert result["reasons"]
    assert result["verdict"] in ("benign", "phishing")

    print(json.dumps({
        "url": url,
        "verdict": result["verdict"],
        "score": result["phishing_score"],
        "reasons": result["reasons"],
    }, indent=2))

print("Candidate integration and explanations PASSED.")
