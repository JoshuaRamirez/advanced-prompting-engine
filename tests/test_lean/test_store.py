"""The measurement store and the trajectory of a thread of texts."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine import MeasurementStore, read_drift, read_trajectory
from advanced_prompting_engine.graph.schema import ALL_FACES

ETHICS = [
    "A nurse owes the patient first; when an order would harm the patient it is right to refuse it.",
    "What does a doctor owe a patient who refuses treatment, and is it ever right to override that choice?",
    "Is it fair to keep a promise to a friend when keeping it would harm someone else who trusted you?",
]
BUILD = [
    "Install the package, run the build script, then check the test output and fix any failing function.",
    "Refactor this function to remove the duplicated parsing, then add a unit test and run the build.",
    "Run the migration script, check the logs for errors, and roll back the deploy if a step fails.",
]


class TestReadTrajectory:
    def test_drift_from_previous_is_read_drift_on_the_same_pair(self):
        t = read_trajectory(ETHICS[:2])
        assert t["steps"][0]["drift_from_previous"] is None
        assert t["steps"][1]["drift_from_previous"] == read_drift(ETHICS[0], ETHICS[1])["drift"]

    def test_a_turn_to_another_subject_drifts_more_from_the_thread_than_staying(self):
        stay = read_trajectory(ETHICS)
        turn = read_trajectory(ETHICS[:2] + BUILD[:1])
        assert turn["steps"][2]["drift_from_signature"] > stay["steps"][2]["drift_from_signature"]

    def test_signature_is_the_mean_raw_profile_of_readable_texts(self):
        t = read_trajectory(ETHICS)
        rows = [read_drift(x, x)["brief"]["faces"] for x in ETHICS]
        for face in ALL_FACES:
            mean = sum(r[face]["raw_score"] for r in rows) / len(rows)
            assert t["signature"][face] == pytest.approx(mean, abs=1e-6)
        assert len(t["signature_leading"]) == 3

    def test_trend_names_what_rises_as_a_thread_moves_from_one_subject_to_another(self):
        t = read_trajectory(ETHICS + BUILD)
        assert t["rising"] and t["falling"]
        assert set(t["rising"]).isdisjoint(t["falling"])
        for face in t["rising"]:
            assert t["trend"][face] > 0
        for face in t["falling"]:
            assert t["trend"][face] < 0

    def test_window_limits_the_signature_to_recent_steps(self):
        texts = BUILD + ETHICS[:1] + BUILD[:1]
        full = read_trajectory(texts)
        recent = read_trajectory(texts, window=1)
        assert recent["steps"][4]["drift_from_signature"] == recent["steps"][4]["drift_from_previous"]
        assert full["steps"][4]["drift_from_signature"] != recent["steps"][4]["drift_from_signature"]

    def test_thin_texts_are_listed_but_not_measured(self):
        t = read_trajectory(["ok", ETHICS[0], "zzqx", ETHICS[1]])
        assert [s["thin"] for s in t["steps"]] == [True, False, True, False]
        assert t["readable"] == 2
        assert t["steps"][0]["drift_from_previous"] is None
        assert t["steps"][3]["drift_from_previous"] == read_drift(ETHICS[0], ETHICS[1])["drift"]
        assert t["rising"] == [] and t["falling"] == []  # too few readable steps for a trend

    def test_nothing_readable_says_so(self):
        t = read_trajectory(["ok", "zzqx"])
        assert t["signature"] is None and t["trend"] is None
        assert t["line"].startswith("no reading")

    def test_rejects_a_single_string_and_a_bad_window(self):
        with pytest.raises(TypeError):
            read_trajectory("one string")
        with pytest.raises(ValueError):
            read_trajectory(ETHICS, window=0)


class TestMeasurementStore:
    def test_store_keeps_scores_by_thread_never_the_text(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        for x in ETHICS:
            store.add(x, thread="a")
        store.add(BUILD[0], thread="b")
        assert store.threads() == ["a", "b"]
        assert [r["step"] for r in store.records("a")] == [0, 1, 2]
        raw = (tmp_path / "m.jsonl").read_text()
        for x in ETHICS + BUILD[:1]:
            assert x not in raw
        rec = json.loads(raw.splitlines()[0])
        assert set(rec["raw"]) == set(ALL_FACES) and len(rec["sha256"]) == 64

    def test_store_trajectory_matches_reading_the_texts_directly(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        for x in ETHICS + BUILD:
            store.add(x, thread="t")
        stored = store.trajectory("t")
        direct = read_trajectory(ETHICS + BUILD)
        assert stored["thread"] == "t"
        assert stored["signature"] == direct["signature"]
        assert [s["drift_from_signature"] for s in stored["steps"]] == [
            s["drift_from_signature"] for s in direct["steps"]
        ]

    def test_an_empty_store_has_no_records(self, tmp_path):
        store = MeasurementStore(tmp_path / "none.jsonl")
        assert store.records() == [] and store.threads() == []
        assert store.trajectory("x")["readable"] == 0


def _blank_out(path, thread):
    """Overwrite ``thread``'s lines in place with unreadable bytes of the same length."""
    lines = path.read_bytes().splitlines(keepends=True)
    out = [b"#" * (len(ln) - 1) + b"\n" if json.loads(ln)["thread"] == thread else ln for ln in lines]
    path.write_bytes(b"".join(out))


class TestStoreIndex:
    def test_add_and_reading_a_thread_do_not_read_other_threads_lines(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        for text in BUILD:
            store.add(text, "other")
        store.add(ETHICS[0], "mine")
        _blank_out(store.path, "other")
        rec = store.add(ETHICS[1], "mine")
        assert rec["step"] == 1
        assert [r["step"] for r in store.records("mine")] == [0, 1]
        assert store.trajectory("mine")["readable"] == 2

    def test_lines_another_writer_added_are_counted(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        store.add(ETHICS[0], "a")
        other = json.loads(store.path.read_text().splitlines()[0])
        with store.path.open("a") as fh:
            fh.write(json.dumps(dict(other, step=1)) + "\n")
        assert store.add(ETHICS[1], "a")["step"] == 2
        assert len(store.records("a")) == 3

    def test_an_index_that_does_not_match_the_file_is_rebuilt(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        for text in ETHICS:
            store.add(text, "a")
        first = store.path.read_text().splitlines()[0]
        store.path.write_text(first + "\n")  # the file replaced by a shorter one
        assert store.add(BUILD[0], "a")["step"] == 1
        store.index_path.write_text("not json")
        assert store.add(BUILD[1], "a")["step"] == 2
        assert store.threads() == ["a"]

    def test_a_store_whose_index_cannot_be_written_still_works(self, tmp_path):
        store = MeasurementStore(tmp_path / "m.jsonl")
        store.index_path.mkdir()  # a folder where the index file would go
        store.add(ETHICS[0], "a")
        assert store.add(ETHICS[1], "a")["step"] == 1
        assert [r["step"] for r in store.records("a")] == [0, 1]
