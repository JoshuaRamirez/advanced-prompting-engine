"""Against words, and the reading's flag when the strongest pull is ranked least."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean import read_lean, read_text
from advanced_prompting_engine.lean.core import _load

# One word ("owe") pulls ethics harder than any word pulls any face, yet the
# rest of the words pull ethics down, so ethics is among the neglected three.
STRONG_YET_LEAST = "we owe the data pipeline schema tests and a benchmark"

TEXTS = [
    STRONG_YET_LEAST,
    "Refactor this Python function so it handles empty input, and add a unit test that proves it.",
    "Write a short essay on why honest criticism matters to an artist, with vivid imagery and a clear argument.",
    "I keep putting off calling my father; help me decide what I owe him and what I want from the call.",
]


@pytest.fixture(scope="module")
def bridge_and_parser():
    return _load()


class TestFaceAgainst:
    def test_pulls_are_negative_and_strongest_first(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        for text in TEXTS:
            for face, words in bridge.face_against(parser._tokenize(text)).items():
                pulls = [w["pull"] for w in words]
                assert all(p <= 0 for p in pulls), face
                assert pulls == sorted(pulls), face

    def test_grounds_and_against_sum_to_relevance(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        for text in TEXTS:
            tokens = parser._tokenize(text)
            disc = bridge.face_relevance(tokens)
            up = bridge.face_grounds(tokens, top_k=10_000)
            down = bridge.face_against(tokens, top_k=10_000)
            for face in ALL_FACES:
                total = sum(w["pull"] for w in up[face]) + sum(w["pull"] for w in down[face])
                assert total == pytest.approx(disc[face], abs=5e-4), face

    def test_no_words_no_against(self, bridge_and_parser):
        bridge, _ = bridge_and_parser
        assert bridge.face_against([]) == {f: [] for f in ALL_FACES}
        assert bridge.face_against(["zzqxv"]) == {f: [] for f in ALL_FACES}

    def test_lean_faces_carry_against(self):
        lean = read_text(STRONG_YET_LEAST)
        assert lean.faces["ethics"].against
        assert all(w["pull"] < 0 for w in lean.faces["ethics"].against)


class TestDisagreement:
    def test_strongest_pull_ranked_least_is_flagged(self):
        lean = read_text(STRONG_YET_LEAST)
        assert "ethics" in {n["face"] for n in lean.neglected}
        assert len(lean.disagreements) == 1
        flag = lean.disagreements[0]
        assert flag["face"] == "ethics"
        assert flag["word"] == "owe"
        assert flag["pull"] == max(g["pull"] for f in ALL_FACES for g in lean.faces[f].grounds)
        assert flag["raw_rank"] >= len(ALL_FACES) - 2
        assert flag["against"] == [w["word"] for w in lean.faces["ethics"].against]
        assert "owe" in flag["why"] and "ethics" in flag["why"]

    def test_no_flag_when_the_strongest_pull_leads(self):
        lean = read_text("What does it mean to live a just and good life, and what do we owe each other?")
        for flag in lean.disagreements:
            assert flag["face"] in {n["face"] for n in lean.neglected}
        tops = [(f, lean.faces[f].grounds[0]["pull"]) for f in ALL_FACES if lean.faces[f].grounds]
        strongest = max(tops, key=lambda t: t[1])[0]
        if strongest not in {n["face"] for n in lean.neglected}:
            assert lean.disagreements == []

    def test_empty_reading_has_no_flag(self):
        assert read_text("").disagreements == []
        assert read_text("zzqxv qqxzv").disagreements == []

    def test_read_lean_carries_it_and_serialises(self):
        result = read_lean(STRONG_YET_LEAST, mode="raw")
        json.dumps(result)
        assert result["raw"]["disagreements"][0]["face"] == "ethics"
        assert result["raw"]["faces"]["ethics"]["against"]

    def test_weights_unchanged_by_the_flag(self, bridge_and_parser):
        from advanced_prompting_engine.graph.schema import PipelineState

        _, parser = bridge_and_parser
        state = PipelineState(raw_input=STRONG_YET_LEAST)
        parser.execute(state)
        lean = read_text(STRONG_YET_LEAST)
        for face in ALL_FACES:
            entry = state.partial_coordinate[face]
            expected = 0.1 if entry is None else round(float(entry["weight"]), 3)
            assert lean.faces[face].weight == expected
