from pathlib import Path
import json

# Update backend application version.

path = Path("backend/app/main.py")
source = path.read_text(encoding="utf-8-sig")
source = source.replace("0.3.0", "0.5.0")
path.write_text(source, encoding="utf-8")

# Update existing application version assertions.

for path in Path("tests").rglob("test_*.py"):
    source = path.read_text(encoding="utf-8-sig")

    if "0.3.0" in source:
        source = source.replace("0.3.0", "0.5.0")
        path.write_text(source, encoding="utf-8")

# Update extension release version.

path = Path("browser-extension/manifest.json")
manifest = json.loads(path.read_text(encoding="utf-8-sig"))
manifest["version"] = "0.5.0"
path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

# Support local verification port for admin mutations.

path = Path("admin-console/src/app/api/admin/[...path]/route.ts")
source = path.read_text(encoding="utf-8-sig")

if "http://127.0.0.1:3002" not in source:
    source = source.replace(
        '"http://127.0.0.1:3000"',
        '"http://127.0.0.1:3000", '
        '"http://127.0.0.1:3002", '
        '"http://localhost:3002"'
    )

path.write_text(source, encoding="utf-8")

print("Backend version updated.")
print("Extension version updated.")
print("Local admin verification origins updated.")
