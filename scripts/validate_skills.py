#!/usr/bin/env python3
"""Validate that every folder under skills/ contains a usable SKILL.md."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate_skill(path: Path) -> list[str]:
    errors = []
    skill_file = path / "SKILL.md"
    if not skill_file.exists():
        return [f"{path.name}: missing SKILL.md"]

    if not ID_RE.match(path.name):
        errors.append(f"{path.name}: folder name must be lowercase kebab-case")

    text = skill_file.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return errors + [f"{path.name}: SKILL.md must start with YAML frontmatter"]

    _, _, rest = text.partition("\n---\n")
    frontmatter = text.split("\n---\n", 1)[0][4:]
    if "\n---\n" not in text:
        return errors + [f"{path.name}: unterminated frontmatter"]

    for field in ("name:", "description:"):
        if not re.search(rf"^{field}\s*\S", frontmatter, re.MULTILINE):
            errors.append(f"{path.name}: frontmatter needs a non-empty {field[:-1]}")

    if len(rest.strip()) < 40:
        errors.append(f"{path.name}: SKILL.md body is too short to be useful")

    return errors


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print(f"Missing {SKILLS_DIR}")
        return 1

    errors = []
    seen = set()
    for path in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()):
        if path.name in seen:
            errors.append(f"{path.name}: duplicate skill ID")
        seen.add(path.name)
        errors.extend(validate_skill(path))

    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1

    print(f"OK: {len(seen)} skill(s) validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
