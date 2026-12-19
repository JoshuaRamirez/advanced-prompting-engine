"""create_prompt_basis carries each face's baseline and score above it, as read_lean does."""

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

def test_every_face_carries_the_same_baseline_as_read_lean(runner):
    basis = runner.run(PROMPT)
    lean = read_lean(PROMPT, mode="raw")["raw"]["faces"]
    for face in ALL_FACES:
        assert basis["coordinate"][face]["baseline"] == lean[face]["baseline"]
        assert basis["coordinate"][face]["above_baseline"] == lean[face]["above_baseline"]
    # The baselines differ by face, so the two scales rank faces differently.
    assert len({basis["coordinate"][f]["baseline"] for f in ALL_FACES}) > 1


def test_above_baseline_is_raw_score_less_baseline(runner):
    basis = runner.run(PROMPT)
    for face in ALL_FACES:
        entry = basis["coordinate"][face]
        # Each of the three numbers is rounded to 4 places on its own.
        assert entry["above_baseline"] == pytest.approx(entry["raw_score"] - entry["baseline"], abs=2e-4)


def test_a_preformed_coordinate_has_no_baseline(runner):
    coordinate = {f: {"x": 5, "y": 5, "weight": 0.5} for f in ALL_FACES}
    basis = runner.run(coordinate)
    for face in ALL_FACES:
        assert basis["coordinate"][face]["baseline"] is None
        assert basis["coordinate"][face]["above_baseline"] is None


def test_compact_and_focused_carry_baseline_as_read_lean(runner):
    lean = read_lean(PROMPT, mode="raw")["raw"]["faces"]
    compact = handle_create_prompt_basis(runner, intent=PROMPT, compact=True)["construction_basis"]
    focused = handle_create_prompt_basis(runner, intent=PROMPT, focused=True)["construction_basis"]
    for face in ALL_FACES:
        assert compact["coordinate"][face]["baseline"] == lean[face]["baseline"]
        assert compact["coordinate"][face]["above_baseline"] == lean[face]["above_baseline"]
    for top in focused["top_faces"]:
        assert top["baseline"] == lean[top["face"]]["baseline"]
        assert top["above_baseline"] == lean[top["face"]]["above_baseline"]
