#!/usr/bin/env python3
"""Optional live check script for validating cloud embeddings against environment keys.

Skips cleanly when no cloud provider extra or API key is configured.
Never prints or commits API keys.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import networkx as nx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from advanced_prompting_engine.cache.embedding import EmbeddingCache
from advanced_prompting_engine.cache.tfidf import TfidfCache
from advanced_prompting_engine.graph.canonical import build_canonical_graph
from advanced_prompting_engine.graph.query import GraphQueryLayer
from advanced_prompting_engine.pipeline.runner import PipelineRunner
from advanced_prompting_engine.providers.factory import get_embedding_provider


def main() -> int:
    test_intent = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Design an ethical framework for autonomous vehicle decision-making"
    )

    try:
        provider = get_embedding_provider()
    except ImportError as exc:
        print(f"Skipping live check: {exc}")
        return 0

    if provider.provider_name == "local":
        print("Provider is 'local' (set APE_EMBEDDING_PROVIDER and an API key in env to test live).")
        return 0

    nodes, edges = build_canonical_graph()
    graph = nx.DiGraph()
    for node in nodes:
        graph.add_node(node["id"], **node)
    for edge in edges:
        graph.add_edge(edge["source_id"], edge["target_id"], **edge)

    query_layer = GraphQueryLayer(graph)
    tfidf_cache = TfidfCache()
    tfidf_cache.initialize(graph)
    emb_cache = EmbeddingCache()

    runner = PipelineRunner(
        graph,
        query_layer,
        emb_cache,
        tfidf_cache,
        embedding_provider=provider,
    )
    basis = runner.run(test_intent)
    coords = basis.get("coordinate", {})
    print(f"Provider: {provider.provider_name} ({provider.model_name}, {provider.dimensions}d)")
    for face, entry in sorted(coords.items(), key=lambda item: item[1].get("weight", 0), reverse=True)[:5]:
        print(f"  {face:<14} x={entry['x']} y={entry['y']} weight={entry['weight']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
