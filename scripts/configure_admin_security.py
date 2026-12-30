from pathlib import Path

path = Path("docker-compose.yml")
source = path.read_text(encoding="utf-8-sig")

anchor = "      ADMIN_API_KEY: ${ADMIN_API_KEY:?Set ADMIN_API_KEY}"

if "ADMIN_CONSOLE_PASSWORD:" not in source:
    assert anchor in source

    source = source.replace(
        anchor,
        anchor + "\n"
        "      ADMIN_CONSOLE_PASSWORD: "
        "${ADMIN_CONSOLE_PASSWORD:?Set ADMIN_CONSOLE_PASSWORD}"
    )

path.write_text(source, encoding="utf-8")

path = Path("scripts/seed_database.py")
source = path.read_text(encoding="utf-8-sig")

anchor = "        seen = set()"

if "first_install = user is None" not in source:
    assert anchor in source

    start = source.index(anchor)
    end = source.index("        db.commit()", start)

    block = source[start:end]

    source = (
        source[:start]
        + "        first_install = user is None\n"
        + "        if first_install:\n"
        + "".join(
            "    " + line if line.strip() else line
            for line in block.splitlines(keepends=True)
        )
        + source[end:]
    )

path.write_text(source, encoding="utf-8")

print("Docker admin authentication configured.")
print("Initial policies restricted to first installation.")
