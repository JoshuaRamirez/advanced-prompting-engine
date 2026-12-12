"""The version is the same in every place it is written, and one script sets them all."""

import importlib.util
import shutil
from pathlib import Path

import pytest

import advanced_prompting_engine
from advanced_prompting_engine import read_lean

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "bump_version.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("bump_version", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bump = _load_script()


def test_every_version_place_agrees():
    versions = bump.read_versions()
    assert bump.disagreements(versions) == [], versions


def test_imported_package_reports_the_written_version():
    assert advanced_prompting_engine.__version__ == bump.read_versions()["pyproject.toml"]


def test_reading_names_the_engine_version():
    reading = read_lean("Name the version.", mode="raw")
    assert reading["engine"] == f"advanced-prompting-engine {advanced_prompting_engine.__version__}"


@pytest.fixture
def repo_copy(tmp_path):
    for rel in ("pyproject.toml", ".claude-plugin/plugin.json",
                "src/advanced_prompting_engine/__init__.py", "CHANGELOG.md"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    return tmp_path


def test_drift_is_named(repo_copy):
    init = repo_copy / "src/advanced_prompting_engine/__init__.py"
    current = bump.read_versions(repo_copy)["__init__.py"]
    init.write_text(init.read_text().replace(f'"{current}"', '"0.0.1"'))
    problems = bump.disagreements(bump.read_versions(repo_copy))
    assert len(problems) == 1
    assert problems[0].startswith("__init__.py: 0.0.1")


def test_set_version_moves_every_place_together(repo_copy):
    changed = bump.set_version("98.7.6", root=repo_copy, date="2030-01-02")
    assert len(changed) == 4
    versions = bump.read_versions(repo_copy)
    assert set(versions.values()) == {"98.7.6"}
    assert "## [98.7.6] - 2030-01-02\n" in (repo_copy / "CHANGELOG.md").read_text()
    # Running it again changes nothing and adds no second heading.
    assert bump.set_version("98.7.6", root=repo_copy) == []
    assert (repo_copy / "CHANGELOG.md").read_text().count("## [98.7.6]") == 1


def test_set_version_refuses_a_non_version(repo_copy):
    with pytest.raises(ValueError):
        bump.set_version("next", root=repo_copy)
