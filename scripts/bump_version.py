#!/usr/bin/env python3
"""Read, check or set the package version in every place it is written.

The version lives in three files that must agree, and the changelog's newest
entry names it:

    pyproject.toml                          version = "X.Y.Z"
    .claude-plugin/plugin.json              "version": "X.Y.Z"
    src/advanced_prompting_engine/__init__.py   __version__ = "X.Y.Z"
    CHANGELOG.md                            ## [X.Y.Z] - YYYY-MM-DD (newest entry)

Usage:
    python3 scripts/bump_version.py              # print each place's version
    python3 scripts/bump_version.py --check      # exit 1 if any place disagrees
    python3 scripts/bump_version.py 0.12.0       # set all three files; add the
                                                 # changelog heading if missing

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")

# (relative path, pattern whose group 2 is the version)
PLACES: dict[str, tuple[str, re.Pattern[str]]] = {
    "pyproject.toml": (
        "pyproject.toml",
        re.compile(r'^(version\s*=\s*")([^"]+)(")', re.MULTILINE),
    ),
    "plugin.json": (
        ".claude-plugin/plugin.json",
        re.compile(r'^(\s*"version"\s*:\s*")([^"]+)(")', re.MULTILINE),
    ),
    "__init__.py": (
        "src/advanced_prompting_engine/__init__.py",
        re.compile(r'^(__version__\s*=\s*")([^"]+)(")', re.MULTILINE),
    ),
}

CHANGELOG = "CHANGELOG.md"
CHANGELOG_ENTRY = re.compile(r"^## \[([^\]]+)\]", re.MULTILINE)


def read_versions(root: Path = ROOT) -> dict[str, str | None]:
    """Each place's version as written; ``None`` where it cannot be found."""
    found: dict[str, str | None] = {}
    for name, (rel, pattern) in PLACES.items():
        match = pattern.search((root / rel).read_text(encoding="utf-8"))
        found[name] = match.group(2) if match else None
    entries = [
        v for v in CHANGELOG_ENTRY.findall((root / CHANGELOG).read_text(encoding="utf-8"))
        if v.lower() != "unreleased"
    ]
    found["CHANGELOG.md"] = entries[0] if entries else None
    return found


def disagreements(versions: dict[str, str | None]) -> list[str]:
    """Plain sentences naming every place that is missing or differs from pyproject.toml."""
    reference = versions.get("pyproject.toml")
    problems = []
    for name, version in versions.items():
        if version is None:
            problems.append(f"{name}: no version found")
        elif reference is not None and version != reference:
            problems.append(f"{name}: {version}, but pyproject.toml says {reference}")
    return problems


def set_version(new: str, root: Path = ROOT, date: str | None = None) -> list[str]:
    """Write ``new`` into the three files; add a changelog heading if it has none.

    Returns the relative paths changed.
    """
    if not SEMVER.match(new):
        raise ValueError(f"not a semantic version: {new!r}")
    changed = []
    for rel, pattern in PLACES.values():
        path = root / rel
        text = path.read_text(encoding="utf-8")
        updated, count = pattern.subn(lambda m: f"{m.group(1)}{new}{m.group(3)}", text, count=1)
        if count != 1:
            raise ValueError(f"{rel}: version line not found")
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed.append(rel)

    path = root / CHANGELOG
    text = path.read_text(encoding="utf-8")
    if new not in CHANGELOG_ENTRY.findall(text):
        heading = f"## [{new}] - {date or _dt.date.today().isoformat()}\n\n"
        first = CHANGELOG_ENTRY.search(text)
        at = first.start() if first else len(text)
        path.write_text(text[:at] + heading + text[at:], encoding="utf-8")
        changed.append(CHANGELOG)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("version", nargs="?", help="set every place to this version")
    parser.add_argument("--check", action="store_true", help="exit 1 if the places disagree")
    parser.add_argument("--date", help="date for a new changelog heading (default today)")
    args = parser.parse_args(argv)

    if args.version:
        for rel in set_version(args.version, date=args.date):
            print(f"updated {rel}")
        return 0

    versions = read_versions()
    for name, version in versions.items():
        print(f"{name:14} {version}")
    problems = disagreements(versions)
    if args.check and problems:
        for line in problems:
            print(f"drift: {line}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
