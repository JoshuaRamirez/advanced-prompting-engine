"""Raw face scores: each face's score before the within-prompt rescale, so prompts can be compared."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine import read_lean
from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean import read_text
from advanced_prompting_engine.lean.core import _load

CODE = "Refactor this Python function so it handles empty input, and add a unit test that proves it."
DUTY = "I keep putting off calling my father; help me decide what I owe him and what is right to do."


@pytest.fixture(scope="module")
def bridge_and_parser():
    return _load()


class TestRawScores:
    def test_every_face_has_a_raw_score_and_a_confidence(self):
        lean = read_text(CODE)
        for face in ALL_FACES:
            reading = lean.faces[face]
            assert isinstance(reading.raw_score, float), face
            assert reading.confidence is None or 0.0 <= reading.confidence <= 1.0, face

    def test_raw_score_is_the_relevance_before_any_rescale(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        relevance = bridge.face_relevance(parser._tokenize(CODE))
        lean = read_text(CODE)
        for face in ALL_FACES:
            assert lean.faces[face].raw_score == pytest.approx(relevance[face], abs=1e-4), face

    def test_raw_scores_compare_across_prompts_where_weights_cannot(self):
        # The rescaled weights put some face near the 0.1 floor in every prompt, so a
        # face's weight says only where it ranks in its own prompt. The raw score is
        # the same measure in every prompt: an ask about duty reads more ethical than
        # an ask about code.
        code, duty = read_text(CODE), read_text(DUTY)
        assert duty.faces["ethics"].raw_score > code.faces["ethics"].raw_score
        assert min(f.weight for f in code.faces.values()) == pytest.approx(0.1, abs=0.05)
        assert min(f.weight for f in duty.faces.values()) == pytest.approx(0.1, abs=0.05)

    def test_unplaced_faces_have_no_confidence(self):
        lean = read_text(CODE)
        for face in ALL_FACES:
            reading = lean.faces[face]
            if reading.evidence == "unmatched":
                assert reading.confidence is None, face
            else:
                assert reading.confidence is not None, face

    def test_empty_text_scores_zero_and_places_nothing(self):
        lean = read_text("")
        for face in ALL_FACES:
            assert lean.faces[face].raw_score == 0.0
            assert lean.faces[face].confidence is None

    def test_raw_scores_survive_to_json(self):
        result = read_lean(DUTY, mode="raw")
        faces = json.loads(json.dumps(result))["raw"]["faces"]
        for face in ALL_FACES:
            assert "raw_score" in faces[face] and "confidence" in faces[face]
