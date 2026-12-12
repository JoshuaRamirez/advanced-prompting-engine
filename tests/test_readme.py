"""The README says what the engine is for, and its Python examples run as written."""

import re
from pathlib import Path

import pytest

README = Path(__file__).resolve().parent.parent / "README.md"
TEXT = README.read_text(encoding="utf-8")
PYTHON_BLOCKS = re.findall(r"```python\n(.*?)```", TEXT, flags=re.DOTALL)


def test_readme_has_python_examples():
    assert PYTHON_BLOCKS


@pytest.mark.parametrize("index", range(len(PYTHON_BLOCKS)))
def test_readme_python_example_runs(index):
    exec(compile(PYTHON_BLOCKS[index], f"README.md python block {index + 1}", "exec"), {})


def test_readme_lead_names_inference_and_measurement():
    lead = TEXT.split("\n## ", 1)[0].lower()
    assert "general-purpose" in lead
    assert "inference" in lead
    assert "measurement" in lead


def test_readme_says_weights_are_ranks_within_a_prompt():
    assert "## What the numbers mean" in TEXT
    assert "ranks within one prompt" in TEXT
