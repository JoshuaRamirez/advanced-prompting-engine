"""The declared dependencies admit only versions the code runs on."""

from __future__ import annotations

import re
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def _requirement(name: str) -> str:
    text = PYPROJECT.read_text()
    match = re.search(rf'"{name}\s*([<>=!~][^"]*)"', text)
    assert match, f"{name} is not a declared dependency"
    return match.group(1).replace(" ", "")


def test_mcp_is_held_below_2():
    # mcp 2 renamed FastMCP (mcp.server.fastmcp is gone), so the server cannot
    # start on it; a fresh install must not resolve it.
    spec = _requirement("mcp")
    assert "<2" in spec.split(","), spec
