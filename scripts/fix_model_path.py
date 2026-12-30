from pathlib import Path
import re

path = Path("backend/app/services/explanation_service.py")
source = path.read_text(encoding="utf-8-sig")

if "from backend.app.core.config import settings" not in source:
    source = (
        "from backend.app.core.config import settings\n"
        + source
    )

source, count = re.subn(
    r"(?m)^MODEL_PATH\s*=.*$",
    "MODEL_PATH = ROOT / settings.model_path",
    source,
)

assert count == 1, "MODEL_PATH assignment not found"

path.write_text(source, encoding="utf-8")

print("Configurable model path fixed successfully.")
