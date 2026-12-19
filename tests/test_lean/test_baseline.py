"""Face baselines: each face's raw score for words that say nothing about it, so faces compare on one scale."""

from __future__ import annotations

import pytest

from advanced_prompting_engine import read_lean
from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean import read_text
from advanced_prompting_engine.lean.core import _load
from advanced_prompting_engine.math.semantic import GeometricBridge

CODE = "Refactor this Python function so it handles empty input, and add a unit test that proves it."

# Real texts that state ethics plainly (public domain).
KANT = (
    "Act only according to that maxim whereby you can at the same time will that it should "
    "become a universal law."
)
UDHR_ARTICLE_1 = (
    "All human beings are born free and equal in dignity and rights. They are endowed with "
    "reason and conscience and should act towards one another in a spirit of brotherhood."
)
HIPPOCRATIC = (
    "I will use treatment to help the sick according to my ability and judgment, but never "
    "with a view to injury and wrong-doing."
)
MILL = (
    "Actions are right in proportion as they tend to promote happiness, wrong as they tend to "
    "produce the reverse of happiness."
)


def _rank(faces: dict, face: str, key: str) -> int:
    return sorted(faces, key=lambda f: faces[f][key], reverse=True).index(face) + 1


class TestBaseline:
    def test_every_face_carries_its_baseline_and_the_score_above_it(self):
        faces = read_lean(CODE, mode="raw")["raw"]["faces"]
        for face in ALL_FACES:
            reading = faces[face]
            assert isinstance(reading["baseline"], float), face
            assert reading["above_baseline"] == pytest.approx(
                reading["raw_score"] - reading["baseline"], abs=2e-4
            ), face

    def test_the_baseline_is_the_same_in_every_prompt(self):
        a, b = read_text(CODE), read_text(KANT)
        for face in ALL_FACES:
            assert a.faces[face].baseline == b.faces[face].baseline, face

    def test_baseline_is_the_squared_idf_mean_of_the_vocabulary(self):
        bridge, _ = _load()
        base = bridge.face_baseline()
        assert set(base) == set(ALL_FACES)
        # The narrowest centroid sits below zero by more than any other; the broadest above.
        assert min(base, key=base.get) == "ethics"
        assert base["ethics"] < 0 < base["ontology"]

    def test_unloaded_bridge_has_zero_baselines(self):
        assert GeometricBridge().face_baseline() == {f: 0.0 for f in ALL_FACES}

    @pytest.mark.parametrize("text", [KANT, UDHR_ARTICLE_1, HIPPOCRATIC, MILL], ids=["kant", "udhr", "hippocratic", "mill"])
    def test_texts_that_state_ethics_plainly_lead_with_ethics_above_baseline(self, text):
        raw = read_lean(text, mode="raw")["raw"]
        assert not raw["thin"]
        assert _rank(raw["faces"], "ethics", "above_baseline") == 1

    def test_raw_score_alone_hides_ethics_in_a_plain_ethical_maxim(self):
        # Ethics' baseline is the lowest of the twelve, so on raw_score Kant's maxim ranks
        # ethics in the middle; above its baseline it leads.
        faces = read_lean(KANT, mode="raw")["raw"]["faces"]
        assert _rank(faces, "ethics", "raw_score") > 3
        assert _rank(faces, "ethics", "above_baseline") == 1
