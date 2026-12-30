from pathlib import Path

path = Path("backend/app/services/explanation_service.py")
source = path.read_text(encoding="utf-8-sig")

if "from backend.app.core.config import settings" not in source:
    source = (
        "from backend.app.core.config import settings\n"
        + source
    )

source = source.replace(
    'MODEL_PATH = ROOT / "models" / "final.joblib"',
    'MODEL_PATH = ROOT / settings.model_path',
)

path.write_text(source, encoding="utf-8")

path = Path("backend/app/core/config.py")
source = path.read_text(encoding="utf-8-sig")

source = source.replace(
    'model_path: str = "models/baseline.joblib"',
    'model_path: str = "models/final.joblib"',
)

path.write_text(source, encoding="utf-8")

path = Path("backend/app/services/reason_formatter.py")
source = path.read_text(encoding="utf-8-sig")

if '"brand_min_edit_distance"' not in source:
    source += '''

FEATURE_DESCRIPTIONS.update({
    "brand_min_edit_distance":
        "The number of character changes needed to resemble a known brand",
    "brand_max_similarity":
        "The similarity of the website name to a known brand",
})

BINARY_DESCRIPTIONS.update({
    "brand_lookalike_flag": (
        "The domain does not closely resemble a configured brand",
        "The domain closely resembles a configured brand",
    ),
    "brand_embedded_flag": (
        "The domain does not contain a configured brand name",
        "The domain contains a configured brand name",
    ),
    "official_brand_domain": (
        "The domain is not in the configured official brand list",
        "The domain is in the configured official brand list",
    ),
})
'''

path.write_text(source, encoding="utf-8")

print("Configurable model loading implemented.")
print("Brand explanations implemented.")
