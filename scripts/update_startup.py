from pathlib import Path

path = Path("docker-compose.yml")
source = path.read_text(encoding="utf-8-sig")

anchor = "python -m scripts.seed_database &&"

replacement = (
    "python -m scripts.seed_database && "
    "python -m scripts.register_release_models && "
    "python -m scripts.sync_active_model &&"
)

if "scripts.sync_active_model" not in source:
    assert anchor in source
    source = source.replace(anchor, replacement)

path.write_text(source, encoding="utf-8")

print("Startup model synchronization configured.")
