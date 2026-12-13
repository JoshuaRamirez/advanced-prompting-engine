"""Drift: how far a piece of writing has moved from its brief, on the raw face scores."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine import read_drift
from advanced_prompting_engine.graph.schema import ALL_FACES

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


class TestReadDrift:
    def test_writing_that_keeps_to_its_brief_drifts_less_than_writing_that_leaves_it(self):
        kept = read_drift(BRIEF, KEPT)
        left = read_drift(BRIEF, LEFT)
        assert kept["drift"] < left["drift"]
        assert kept["fit"] > left["fit"]

    def test_a_text_against_itself_has_no_drift(self):
        same = read_drift(BRIEF, BRIEF)
        assert same["fit"] == pytest.approx(1.0)
        assert same["drift"] == pytest.approx(0.0)
        assert same["dropped"] == [] and same["added"] == []

    def test_drift_is_in_range_and_follows_fit(self):
        r = read_drift(BRIEF, LEFT)
        assert -1.0 <= r["fit"] <= 1.0
        assert 0.0 <= r["drift"] <= 1.0
        assert r["drift"] == pytest.approx((1 - r["fit"]) / 2, abs=1e-3)

    def test_compared_on_raw_scores_not_rescaled_weights(self):
        r = read_drift(BRIEF, LEFT)
        for face in ALL_FACES:
            f = r["faces"][face]
            assert f["brief"] == r["brief"]["faces"][face]["raw_score"]
            assert f["writing"] == r["writing"]["faces"][face]["raw_score"]
            assert f["delta"] == pytest.approx(f["writing"] - f["brief"], abs=1e-4)

    def test_dropped_and_added_name_leading_faces_that_fell_to_the_lower_half(self):
        r = read_drift(BRIEF, LEFT)
        for face in r["dropped"]:
            assert r["faces"][face]["brief_rank"] <= 3 and r["faces"][face]["writing_rank"] > 6
        for face in r["added"]:
            assert r["faces"][face]["writing_rank"] <= 3 and r["faces"][face]["brief_rank"] > 6
        assert r["dropped"] or r["added"]

    def test_line_names_the_drift(self):
        r = read_drift(BRIEF, LEFT)
        assert r["line"].startswith(f"drift {r['drift']:.2f} from the brief")

    def test_no_known_words_gives_no_reading(self):
        r = read_drift(BRIEF, "zzqx vvbn")
        assert r["fit"] is None and r["drift"] is None
        assert r["line"].startswith("no reading")

    def test_result_is_json(self):
        json.dumps(read_drift(BRIEF, KEPT))
