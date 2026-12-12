"""Grounds: the words behind each face's score, and the plain top-level call."""

from __future__ import annotations

import json

import pytest

from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean import read_text
from advanced_prompting_engine.lean.core import _load

# Three unlike prompts: code, writing, a personal ask.
UNLIKE = {
    "code": "Refactor this Python function so it handles empty input, and add a unit test that proves it.",
    "writing": "Write a short essay on why honest criticism matters to an artist, with vivid imagery and a clear argument.",
    "personal": "I keep putting off calling my father; help me decide what I owe him and what I want from the call.",
}


@pytest.fixture(scope="module")
def bridge_and_parser():
    return _load()


class TestFaceGrounds:
    def test_every_face_has_a_list(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        grounds = bridge.face_grounds(parser._tokenize(UNLIKE["code"]))
        assert set(grounds) == set(ALL_FACES)

    def test_grounds_are_prompt_words_strongest_first(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        tokens = parser._tokenize(UNLIKE["writing"])
        for face, words in bridge.face_grounds(tokens).items():
            pulls = [g["pull"] for g in words]
            assert pulls == sorted(pulls, reverse=True), face
            assert all(p > 0 for p in pulls), face
            assert all(g["word"] in tokens for g in words), face
            assert len(words) <= 3

    def test_pulls_add_up_to_the_face_relevance(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        tokens = parser._tokenize(UNLIKE["personal"])
        relevance = bridge.face_relevance(tokens)
        tokens_used, rows, weights = bridge._token_rows(tokens)
        w = weights ** 2
        for i, face in enumerate(bridge._faces):
            total = float((rows[:, i] * w).sum() / w.sum())
            assert total == pytest.approx(relevance[face], abs=1e-6)
            # positive grounds (all of them) are at least the net relevance
            all_pos = bridge.face_grounds(tokens, top_k=10_000)[face]
            assert sum(g["pull"] for g in all_pos) >= relevance[face] - 1e-3

    def test_a_face_with_positive_relevance_has_grounds(self, bridge_and_parser):
        bridge, parser = bridge_and_parser
        for text in UNLIKE.values():
            tokens = parser._tokenize(text)
            relevance = bridge.face_relevance(tokens)
            grounds = bridge.face_grounds(tokens)
            for face in ALL_FACES:
                if relevance[face] > 1e-6:
                    assert grounds[face], (text, face)

    def test_no_words_no_grounds(self, bridge_and_parser):
        bridge, _ = bridge_and_parser
        assert bridge.face_grounds([]) == {f: [] for f in ALL_FACES}
        assert bridge.face_grounds(["zzqxv"]) == {f: [] for f in ALL_FACES}


class TestReadingCarriesGrounds:
    @pytest.mark.parametrize("kind", sorted(UNLIKE))
    def test_leading_faces_are_grounded(self, kind):
        lean = read_text(UNLIKE[kind])
        assert lean.leading
        for face in lean.leading:
            assert lean.faces[face].grounds, (kind, face)

    def test_grounds_survive_to_dict_and_json(self):
        d = read_text(UNLIKE["code"]).to_dict()
        json.dumps(d)
        for face in ALL_FACES:
            assert isinstance(d["faces"][face]["grounds"], list)

    def test_empty_text_has_empty_grounds(self):
        lean = read_text("")
        assert all(lean.faces[f].grounds == [] for f in ALL_FACES)


class TestPlainCall:
    def test_top_level_read_lean(self):
        from advanced_prompting_engine import read_lean

        result = read_lean(UNLIKE["personal"], mode="raw")
        assert result["line"].startswith("leans ")
        top = result["raw"]["leading"][0]
        assert result["raw"]["faces"][top]["grounds"]

    def test_unknown_attribute_still_raises(self):
        import advanced_prompting_engine

        with pytest.raises(AttributeError):
            advanced_prompting_engine.no_such_thing  # noqa: B018
