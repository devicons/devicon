"""Whole-repository consistency audit for devicons/devicon.

The existing check_icon_pr.py validates only the single icon named in a PR
title, and only on icon PRs. This audit checks every entry in devicon.json
against the files on disk, so drift that accumulates between releases
(orphan files, stale aliases, duplicate altnames, font/svg mismatches)
is caught in one pass.

Read-only: prints a report, exits 1 if any error-level issue is found.
Usage: python audit_devicon.py [repo_root]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

COLOR_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
VALID_VERSIONS = {"original", "plain", "line", "original-wordmark", "plain-wordmark", "line-wordmark"}


def audit(root: Path):
    errors: list[str] = []
    warnings: list[str] = []
    icons = json.loads((root / "devicon.json").read_text(encoding="utf-8"))
    icons_dir = root / "icons"

    names = [i["name"] for i in icons]
    if names != sorted(names):
        errors.append("devicon.json is not sorted by name")
    seen_names: set[str] = set()
    seen_altnames: dict[str, str] = {}

    json_names = set()
    for icon in icons:
        name = icon["name"]
        json_names.add(name)
        if name in seen_names:
            errors.append(f"duplicate icon name: {name}")
        seen_names.add(name)

        for alt in icon.get("altnames", []):
            if alt in seen_altnames and seen_altnames[alt] != name:
                errors.append(f"altname '{alt}' claimed by both {seen_altnames[alt]} and {name}")
            seen_altnames[alt] = name
            if alt in json_names and alt != name:
                warnings.append(f"altname '{alt}' of {name} collides with an icon name")

        if not COLOR_RE.match(icon.get("color", "")):
            errors.append(f"{name}: color '{icon.get('color')}' is not #RGB or #RRGGBB")

        versions = icon.get("versions", {})
        svg_versions = versions.get("svg", [])
        font_versions = versions.get("font", [])
        for v in svg_versions + font_versions:
            if v not in VALID_VERSIONS:
                errors.append(f"{name}: unknown version '{v}'")

        icon_dir = icons_dir / name
        if not icon_dir.is_dir():
            errors.append(f"{name}: directory icons/{name} missing")
            continue
        on_disk = {p.stem.removeprefix(f"{name}-") for p in icon_dir.glob("*.svg")}
        expected = set(svg_versions)
        alias_targets = {a.get("alias") for a in icon.get("aliases", [])}
        for v in sorted(expected - on_disk):
            errors.append(f"{name}: svg version '{v}' listed but icons/{name}/{name}-{v}.svg missing")
        for v in sorted(on_disk - expected):
            errors.append(f"{name}: file icons/{name}/{name}-{v}.svg exists but version not listed in devicon.json")
        for v in font_versions:
            if v not in expected and v not in alias_targets and v not in on_disk:
                errors.append(f"{name}: font version '{v}' has no svg version, alias, or file to build from")

        for alias in icon.get("aliases", []):
            base, alias_name = alias.get("base"), alias.get("alias")
            if base not in svg_versions:
                errors.append(f"{name}: alias '{alias_name}' base '{base}' is not an svg version")
            if alias_name in svg_versions:
                warnings.append(f"{name}: alias '{alias_name}' duplicates a real svg version")

    disk_dirs = {p.name for p in icons_dir.iterdir() if p.is_dir()}
    for orphan in sorted(disk_dirs - json_names):
        errors.append(f"orphan directory icons/{orphan} has no devicon.json entry")

    return errors, warnings


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    errors, warnings = audit(root)
    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"\n{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
