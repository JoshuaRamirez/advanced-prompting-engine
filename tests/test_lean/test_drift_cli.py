"""ape-drift: the drift reading and its fit and drift checks from the command line."""

from __future__ import annotations

import io
import json

from advanced_prompting_engine import read_drift
from advanced_prompting_engine.lean import drift_cli

BRIEF = (
    "Write a short guide for new nurses on when it is right to refuse an order from a doctor: "
    "what they owe the patient, what they owe the doctor, and how to decide."
)
KEPT = (
    "A nurse owes the patient first. When an order would harm the patient, it is right to refuse it, "
    "say why, and take the duty up the chain; obeying is not a defence when the harm was plain."
)
LEFT = (
    "Install the package, run the build script, then check the test output and fix any failing "
    "function before you merge the branch."
)
UNKNOWN = "qzxv wrplk ghjt"


def _run(capsys, argv, stdin=None, monkeypatch=None):
    if stdin is not None:
        monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    code = drift_cli.main(argv)
    return code, capsys.readouterr().out


class TestReading:
    def test_inline_texts_give_the_same_reading_as_the_plain_call(self, capsys):
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", LEFT])
        assert code == 0
        got = json.loads(out)
        want = read_drift(BRIEF, LEFT)
        assert got["fit"] == want["fit"] and got["drift"] == want["drift"]
        assert got["dropped"] == want["dropped"] and got["added"] == want["added"]
        assert "checks" not in got

    def test_files(self, capsys, tmp_path):
        b, w = tmp_path / "brief.md", tmp_path / "writing.md"
        b.write_text(BRIEF, encoding="utf-8")
        w.write_text(KEPT, encoding="utf-8")
        code, out = _run(capsys, ["--brief-file", str(b), "--writing-file", str(w)])
        assert code == 0
        assert json.loads(out)["fit"] == read_drift(BRIEF, KEPT)["fit"]

    def test_stdin_json(self, capsys, monkeypatch):
        code, out = _run(capsys, [], json.dumps({"brief": BRIEF, "writing": KEPT}), monkeypatch)
        assert code == 0
        assert json.loads(out)["drift"] == read_drift(BRIEF, KEPT)["drift"]

    def test_line(self, capsys):
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", LEFT, "--line"])
        assert code == 0
        assert out.strip() == read_drift(BRIEF, LEFT)["line"]


class TestChecks:
    def test_fit_check_passes_on_kept_and_fails_on_left_at_a_limit_between_them(self, capsys):
        kept, left = read_drift(BRIEF, KEPT)["fit"], read_drift(BRIEF, LEFT)["fit"]
        limit = round((kept + left) / 2, 3)
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", KEPT, "--min-fit", str(limit)])
        assert code == 0
        assert json.loads(out)["checks"]["fit"] == {"limit": limit, "value": kept, "pass": True}
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", LEFT, "--min-fit", str(limit)])
        assert code == 1
        assert json.loads(out)["checks"]["fit"]["pass"] is False

    def test_drift_check_passes_on_kept_and_fails_on_left(self, capsys):
        kept, left = read_drift(BRIEF, KEPT)["drift"], read_drift(BRIEF, LEFT)["drift"]
        limit = round((kept + left) / 2, 3)
        assert _run(capsys, ["--brief", BRIEF, "--writing", KEPT, "--max-drift", str(limit)])[0] == 0
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", LEFT, "--max-drift", str(limit), "--line"])
        assert code == 1
        assert out.strip().endswith("drift check failed")

    def test_both_checks_and_limits_from_stdin(self, capsys, monkeypatch):
        req = {"brief": BRIEF, "writing": BRIEF, "min_fit": 0.9, "max_drift": 0.05}
        code, out = _run(capsys, [], json.dumps(req), monkeypatch)
        assert code == 0
        checks = json.loads(out)["checks"]
        assert checks["fit"]["pass"] is True and checks["drift"]["pass"] is True

    def test_no_reading_exits_3_and_the_check_is_unread(self, capsys):
        code, out = _run(capsys, ["--brief", BRIEF, "--writing", UNKNOWN, "--max-drift", "0.2"])
        assert code == 3
        got = json.loads(out)
        assert got["fit"] is None
        assert got["checks"]["drift"] == {"limit": 0.2, "value": None, "pass": None}


class TestBadInput:
    def test_missing_writing_exits_2(self, capsys):
        code, out = _run(capsys, ["--brief", BRIEF])
        assert code == 2 and json.loads(out)["status"] == "error"

    def test_inline_and_file_for_one_text_exits_2(self, capsys, tmp_path):
        p = tmp_path / "b.md"
        p.write_text(BRIEF, encoding="utf-8")
        code, _ = _run(capsys, ["--brief", BRIEF, "--brief-file", str(p), "--writing", KEPT])
        assert code == 2

    def test_missing_file_exits_2(self, capsys, tmp_path):
        code, _ = _run(capsys, ["--brief-file", str(tmp_path / "none.md"), "--writing", KEPT])
        assert code == 2

    def test_stdin_not_json_exits_2(self, capsys, monkeypatch):
        assert _run(capsys, [], "not json", monkeypatch)[0] == 2

    def test_limit_not_a_number_exits_2(self, capsys, monkeypatch):
        req = {"brief": BRIEF, "writing": KEPT, "max_drift": "0.2"}
        assert _run(capsys, [], json.dumps(req), monkeypatch)[0] == 2
