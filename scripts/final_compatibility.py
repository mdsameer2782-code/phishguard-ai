from pathlib import Path

def read(name):
    return Path(name).read_text(encoding="utf-8-sig")

def write(name, source):
    Path(name).write_text(source, encoding="utf-8")

# 1. Fix model metrics page for candidate models.

name = "admin-console/src/app/models/page.tsx"
source = read(name)

source = source.replace(
    "metrics.comparison.map(",
    "(metrics.comparison ?? []).map("
)

source = source.replace(
    "{metrics.selected_model}",
    '{metrics.selected_model ?? "Random Forest"}'
)

source = source.replace(
    "  training_samples: number;",
    "  training_samples?: number;\n"
    "  total_training_samples?: number;"
)

source = source.replace(
    '["Training", metrics.training_samples]',
    '["Training", metrics.training_samples ?? '
    'metrics.total_training_samples ?? "Not recorded"]'
)

source = source.replace(
    "{Number(value).toLocaleString()}",
    '{typeof value === "number" ? '
    'value.toLocaleString() : value ?? "Not recorded"}'
)

write(name, source)

# 2. Use configured model path in health endpoint.

name = "backend/app/main.py"
source = read(name)

if "from backend.app.core.config import settings" not in source:
    source = (
        "from backend.app.core.config import settings\n"
        + source
    )

source = source.replace(
    'MODEL_PATH = ROOT / "models" / "final.joblib"',
    'MODEL_PATH = ROOT / settings.model_path'
)

write(name, source)

# 3. Restrict extension storage access.

name = "browser-extension/background.js"
source = read(name)

if "TRUSTED_CONTEXTS" not in source:
    source = '''chrome.storage.local.setAccessLevel({
    accessLevel: "TRUSTED_CONTEXTS"
}).catch(console.error);

''' + source

# Redact URLs in persistent warning records.
if "function privateWarning" not in source:
    source = '''function privateWarning(result) {
    const parsed = new URL(result.url);

    return {
        ...result,
        url: parsed.origin,
        status: "complete"
    };
}

''' + source

import re

source = re.sub(
    r'(\[`warning_\$\{tabId\}`\]:)\s*'
    r'\{\s*status: "complete",\s*\.\.\.result\s*\}',
    r'\1 privateWarning(result)',
    source
)

write(name, source)

print("Model metrics compatibility updated.")
print("Health model path updated.")
print("Extension storage privacy updated.")
