"""The construction basis as a plain Python call, without the MCP server.

``create_prompt_basis(intent=...)`` runs the same eight pipeline stages as the
``create_prompt_basis`` MCP tool and returns the same construction basis, as a
dict. It builds the canonical graph in memory once per process (about a second)
and needs no database, server or model. It reads the shipped canonical graph
only: constructs added with the ``extend_schema`` tool live in the server's
database and are not seen here.
"""

from __future__ import annotations

_pipeline = None


def _build_pipeline():
    import networkx as nx

    from advanced_prompting_engine.cache.tfidf import TfidfCache
    from advanced_prompting_engine.graph.canonical import build_canonical_graph
    from advanced_prompting_engine.graph.query import GraphQueryLayer
    from advanced_prompting_engine.graph.schema import SYMMETRIC_RELATIONS
    from advanced_prompting_engine.pipeline.runner import PipelineRunner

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
    # The embedding cache is a stub in v2 (no stage reads it), so none is passed.
    return PipelineRunner(G, GraphQueryLayer(G), None, tfidf)


def _get_pipeline():
    global _pipeline
    if _pipeline is None:
        _pipeline = _build_pipeline()
    return _pipeline


def create_prompt_basis(
    intent: str | None = None,
    coordinate: dict | None = None,
    compact: bool = False,
    focused: bool = False,
) -> dict:
    """Measure an intent (or take a pre-formed coordinate) and return its construction basis.

    Give ``intent`` (natural language) or ``coordinate`` (the 12 faces, each
    ``{"x", "y", "weight"}``), not both. ``compact`` returns the summary fields
    only; ``focused`` (which wins over ``compact``) returns the guidance-centric
    reading. The dict is the MCP tool's ``construction_basis``. Raises
    ``ValueError`` for bad input, where the tool returns ``status: "error"``.
    """
    from advanced_prompting_engine.tools.create_prompt_basis import handle_create_prompt_basis

    result = handle_create_prompt_basis(
        _get_pipeline(), intent=intent, coordinate=coordinate, compact=compact, focused=focused
    )
    if result.get("status") != "success":
        raise ValueError(result.get("message", "create_prompt_basis failed"))
    return result["construction_basis"]
