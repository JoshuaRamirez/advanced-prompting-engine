"""ape-lean --store/--thread: each reading is kept in a thread of a measurement store."""

from __future__ import annotations

import json

from advanced_prompting_engine import MeasurementStore, read_trajectory
from advanced_prompting_engine.lean import cli

PROMPTS = [
    "clear the unblocked work and tell me what is left",
    "why does the release wait on the test queue",
    "write the plan for the next measurement and say what it should show",
]


class TestCliStore:
    def test_each_call_appends_one_step_to_its_thread(self, tmp_path, capsys):
        path = tmp_path / "m.jsonl"
        for i, p in enumerate(PROMPTS):
            assert cli.main(["--text", p, "--mode", "raw", "--store", str(path), "--thread", "s1"]) == 0
            out = json.loads(capsys.readouterr().out)
            assert out["stored"]["thread"] == "s1"
            assert out["stored"]["step"] == i
            assert out["stored"]["steps"] == i + 1
            assert out["stored"]["line"]
        records = MeasurementStore(path).records("s1")
        assert [r["step"] for r in records] == [0, 1, 2]
        assert all("text" not in r for r in records)

    def test_trajectory_matches_read_trajectory(self, tmp_path, capsys):
        path = tmp_path / "m.jsonl"
        for p in PROMPTS:
            cli.main(["--text", p, "--store", str(path), "--thread", "s1"])
        capsys.readouterr()
        kept = MeasurementStore(path).trajectory("s1")
        direct = read_trajectory(PROMPTS)
        assert kept["line"] == direct["line"]
        assert kept["signature"] == direct["signature"]

    def test_threads_are_kept_apart(self, tmp_path, capsys):
        path = tmp_path / "m.jsonl"
        cli.main(["--text", PROMPTS[0], "--store", str(path), "--thread", "a"])
        cli.main(["--text", PROMPTS[1], "--store", str(path), "--thread", "b"])
        capsys.readouterr()
        store = MeasurementStore(path)
        assert store.threads() == ["a", "b"]
        assert len(store.records("a")) == 1

    def test_line_output_is_unchanged_and_still_stores(self, tmp_path, capsys):
        path = tmp_path / "m.jsonl"
        assert cli.main(["--text", PROMPTS[0], "--mode", "raw", "--line"]) == 0
        plain = capsys.readouterr().out
        assert cli.main(["--text", PROMPTS[0], "--mode", "raw", "--line", "--store", str(path)]) == 0
        assert capsys.readouterr().out == plain
        assert len(MeasurementStore(path).records("default")) == 1

    def test_no_store_writes_nothing_and_adds_no_key(self, tmp_path, capsys, monkeypatch):
        monkeypatch.chdir(tmp_path)
        assert cli.main(["--text", PROMPTS[0], "--mode", "raw"]) == 0
        assert "stored" not in json.loads(capsys.readouterr().out)
        assert list(tmp_path.iterdir()) == []

    def test_blank_thread_exits_2(self, tmp_path, capsys):
        assert cli.main(["--text", PROMPTS[0], "--store", str(tmp_path / "m.jsonl"), "--thread", "  "]) == 2
        assert json.loads(capsys.readouterr().out)["status"] == "error"

    def test_unwritable_store_keeps_the_reading(self, tmp_path, capsys):
        blocker = tmp_path / "file"
        blocker.write_text("x")
        assert cli.main(["--text", PROMPTS[0], "--store", str(blocker / "m.jsonl")]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["line"]
        assert out["stored"]["status"] == "error"
