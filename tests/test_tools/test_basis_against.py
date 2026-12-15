"""create_prompt_basis carries each face's against words, as read_lean does."""

from __future__ import annotations

import networkx as nx
import pytest

from advanced_prompting_engine import read_lean
from advanced_prompting_engine.cache.tfidf import TfidfCache
from advanced_prompting_engine.graph.canonical import build_canonical_graph
from advanced_prompting_engine.graph.query import GraphQueryLayer
from advanced_prompting_engine.graph.schema import ALL_FACES, SYMMETRIC_RELATIONS
from advanced_prompting_engine.pipeline.runner import PipelineRunner
from advanced_prompting_engine.tools.create_prompt_basis import handle_create_prompt_basis

PROMPT = "Decide what we owe a parent who can no longer care for herself, and why it matters."


@pytest.fixture(scope="module")
def runner():
    nodes, edges = build_canonical_graph()
    G = nx.DiGraph()
    for n in nodes:
        G.add_node(n["id"], **n)
    for e in edges:
        G.add_edge(e["source_id"], e["target_id"], **e)
        if e.get("relation") in SYMMETRIC_RELATIONS:
            rev = {k: v for k, v in e.items() if k not in ("source_id", "target_id")}
            G.add_edge(e["target_id"], e["source_id"], source_id=e["target_id"], target_id=e["source_id"], **rev)
    tfidf = TfidfCache()
    tfidf.initialize(G)
    return PipelineRunner(G, GraphQueryLayer(G), None, tfidf)


def test_every_face_carries_the_same_against_words_as_read_lean(runner):
    basis = runner.run(PROMPT)
    lean = read_lean(PROMPT, mode="raw")["raw"]["faces"]
    for face in ALL_FACES:
        assert basis["coordinate"][face]["against"] == lean[face]["against"]
    assert any(basis["coordinate"][f]["against"] for f in ALL_FACES)


def test_against_pulls_are_negative_strongest_first(runner):
    basis = runner.run(PROMPT)
    for face in ALL_FACES:
        pulls = [a["pull"] for a in basis["coordinate"][face]["against"]]
        assert pulls == sorted(pulls)
        assert all(p <= 0 for p in pulls)


def test_a_preformed_coordinate_has_no_against_words(runner):
    coordinate = {f: {"x": 5, "y": 5, "weight": 0.5} for f in ALL_FACES}
    basis = runner.run(coordinate)
    assert all(basis["coordinate"][f]["against"] == [] for f in ALL_FACES)


def test_compact_and_focused_name_the_against_words(runner):
    full = handle_create_prompt_basis(runner, intent=PROMPT)["construction_basis"]
    compact = handle_create_prompt_basis(runner, intent=PROMPT, compact=True)["construction_basis"]
    focused = handle_create_prompt_basis(runner, intent=PROMPT, focused=True)["construction_basis"]
    for face in ALL_FACES:
        assert compact["coordinate"][face]["against"] == [a["word"] for a in full["coordinate"][face]["against"]]
    for top in focused["top_faces"]:
        assert top["against"] == [a["word"] for a in full["coordinate"][top["face"]]["against"]]
