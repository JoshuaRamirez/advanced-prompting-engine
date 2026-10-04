#!/usr/bin/env python3
import sys
import json
import networkx as nx

from advanced_prompting_engine.cache.embedding import EmbeddingCache
from advanced_prompting_engine.cache.tfidf import TfidfCache
from advanced_prompting_engine.graph.canonical import build_canonical_graph
from advanced_prompting_engine.graph.query import GraphQueryLayer
from advanced_prompting_engine.graph.schema import SYMMETRIC_RELATIONS
from advanced_prompting_engine.pipeline.runner import PipelineRunner
from advanced_prompting_engine.tools.create_prompt_basis import handle_create_prompt_basis

def main():
    if len(sys.argv) < 2:
        print("Usage: python evaluate_prose.py '<prose>'")
        sys.exit(1)
    
    intent = sys.argv[1]
    
    # Initialize Pipeline Runner
    nodes, edges = build_canonical_graph()
    G = nx.DiGraph()
    for n in nodes: G.add_node(n["id"], **n)
    for e in edges: G.add_edge(e["source_id"], e["target_id"], **e)
    for e in edges:
        if e.get("relation") in SYMMETRIC_RELATIONS:
            G.add_edge(
                e["target_id"], e["source_id"],
                **{k: v for k, v in e.items() if k not in ("source_id", "target_id")},
                source_id=e["target_id"], target_id=e["source_id"]
            )
    
    ec = EmbeddingCache()
    ec.initialize(G)
    tc = TfidfCache()
    tc.initialize(G)
    ql = GraphQueryLayer(G)
    pipeline = PipelineRunner(G, ql, ec, tc)
    
    # Run the philosophical engine on the provided prose
    result = handle_create_prompt_basis(pipeline, intent=intent, compact=True)
    
    # Output the manifold coordinates and insights
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
