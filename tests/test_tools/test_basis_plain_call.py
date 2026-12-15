"""create_prompt_basis is a plain Python call, returning what the MCP tool returns."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from advanced_prompting_engine import create_prompt_basis
from advanced_prompting_engine.basis import _get_pipeline
from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.tools.create_prompt_basis import handle_create_prompt_basis

PROMPT = "Decide what we owe a parent who can no longer care for herself, and why it matters."


def test_full_basis_matches_the_tool_handler():
    basis = create_prompt_basis(intent=PROMPT)
    tool = handle_create_prompt_basis(_get_pipeline(), intent=PROMPT)
    assert tool["status"] == "success"
    assert json.dumps(basis, sort_keys=True, default=str) == json.dumps(
        tool["construction_basis"], sort_keys=True, default=str
    )
    assert set(basis["coordinate"]) == set(ALL_FACES)
    assert any(basis["coordinate"][f]["grounds"] for f in ALL_FACES)


def test_compact_and_focused_outputs():
    compact = create_prompt_basis(intent=PROMPT, compact=True)
    assert set(compact["coordinate"]) == set(ALL_FACES)
    focused = create_prompt_basis(intent=PROMPT, focused=True, compact=True)
    assert len(focused["top_faces"]) == 5
    assert "guidance" in focused


def test_pre_formed_coordinate():
    coordinate = {f: {"x": 5, "y": 5, "weight": 0.5} for f in ALL_FACES}
    basis = create_prompt_basis(coordinate=coordinate)
    assert set(basis["coordinate"]) == set(ALL_FACES)


@pytest.mark.parametrize("kwargs", [{}, {"intent": PROMPT, "coordinate": {"ontology": {"x": 1, "y": 1, "weight": 1}}}])
def test_bad_input_raises(kwargs):
    with pytest.raises(ValueError):
        create_prompt_basis(**kwargs)


def test_does_not_import_the_mcp_server():
    import advanced_prompting_engine

    src = str(Path(advanced_prompting_engine.__file__).resolve().parents[1])
    code = (
        "import sys\n"
        f"sys.path.insert(0, {src!r})\n"
        "from advanced_prompting_engine import create_prompt_basis\n"
        "create_prompt_basis(intent='Plan a careful test of the new parser.', compact=True)\n"
        "print('mcp' in sys.modules, 'advanced_prompting_engine.server' in sys.modules)\n"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True, cwd="/").stdout.split()
    assert out == ["False", "False"]
