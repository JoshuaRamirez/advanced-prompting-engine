"""Tests for IntentParser and PipelineRunner cloud embedding wiring and fallback."""

from unittest import mock

import networkx as nx
import numpy as np
import pytest

from advanced_prompting_engine.cache.tfidf import TfidfCache
from advanced_prompting_engine.graph.canonical import build_canonical_graph
from advanced_prompting_engine.graph.query import GraphQueryLayer
from advanced_prompting_engine.graph.schema import ALL_FACES, GRID_SIZE, PipelineState, SYMMETRIC_RELATIONS
from advanced_prompting_engine.math.cloud_bridge import CloudSemanticBridge
from advanced_prompting_engine.math.semantic import GeometricBridge
from advanced_prompting_engine.pipeline.intent_parser import IntentParser
from advanced_prompting_engine.pipeline.runner import PipelineRunner
from advanced_prompting_engine.providers.base import BaseEmbeddingProvider


class _FakeCloudProvider(BaseEmbeddingProvider):
    """Deterministic fake provider whose vector strongly aligns with ethics."""

    def __init__(self, target_vec: np.ndarray):
        self._target_vec = target_vec

    @property
    def provider_name(self) -> str:
        return "fake-cloud"

    @property
    def model_name(self) -> str:
        return "fake-embed-v1"

    @property
    def dimensions(self) -> int:
        return int(self._target_vec.shape[0])

    def is_available(self) -> bool:
        return True

    def embed_text(self, text: str) -> np.ndarray | None:
        return self._target_vec


def _build_orthogonal_cloud_bridge(dims: int = 32) -> CloudSemanticBridge:
    face_centroids = np.eye(len(ALL_FACES), dims, dtype=np.float32)
    axis_directions = np.zeros((len(ALL_FACES) * 2, dims), dtype=np.float32)
    # Give ethics high x/y direction along dimension 12, others neutral along dim 13
    for idx in range(len(ALL_FACES) * 2):
        axis_directions[idx, 13] = 1.0
    ethics_idx = ALL_FACES.index("ethics")
    axis_directions[ethics_idx * 2, :] = 0.0
    axis_directions[ethics_idx * 2, 12] = 1.0
    axis_directions[ethics_idx * 2 + 1, :] = 0.0
    axis_directions[ethics_idx * 2 + 1, 12] = 1.0

    phase_centroids = np.zeros((3, dims), dtype=np.float32)
    phase_centroids[0, 0] = 1.0
    phase_centroids[1, ALL_FACES.index("ethics")] = 1.0
    phase_centroids[2, ALL_FACES.index("praxeology")] = 1.0

    return CloudSemanticBridge.from_arrays(
        face_centroids=face_centroids,
        axis_directions=axis_directions,
        cal_low=np.full(len(ALL_FACES) * 2, -0.5, dtype=np.float32),
        cal_high=np.full(len(ALL_FACES) * 2, 0.5, dtype=np.float32),
        phase_centroids=phase_centroids,
        provider="fake-cloud",
    )


@pytest.fixture(scope="module")
def graph_components():
    nodes, edges = build_canonical_graph()
    graph = nx.DiGraph()
    for node in nodes:
        graph.add_node(node["id"], **node)
    for edge in edges:
        graph.add_edge(edge["source_id"], edge["target_id"], **edge)
        if edge.get("relation") in SYMMETRIC_RELATIONS:
            rev = {k: v for k, v in edge.items() if k not in ("source_id", "target_id")}
            graph.add_edge(
                edge["target_id"],
                edge["source_id"],
                source_id=edge["target_id"],
                target_id=edge["source_id"],
                **rev,
            )
    query = GraphQueryLayer(graph)
    tfidf_cache = TfidfCache()
    tfidf_cache.initialize(graph)
    return graph, query, tfidf_cache


class TestIntentParserCloud:
    def test_cloud_provider_changes_vectors_and_leaves_neutral_low_relevance_unresolved(self):
        geom_bridge = GeometricBridge()
        geom_bridge.load()
        cloud_bridge = _build_orthogonal_cloud_bridge(dims=32)

        # Point strongly at ethics + evaluation/applied faces, zero on ontology, and positive on dim 12
        vec = np.zeros(32, dtype=np.float32)
        vec[ALL_FACES.index("ethics")] = 0.55
        vec[ALL_FACES.index("axiology")] = 0.40
        vec[ALL_FACES.index("teleology")] = 0.40
        vec[ALL_FACES.index("praxeology")] = 0.40
        vec[12] = 0.70
        vec = vec / np.linalg.norm(vec)

        provider = _FakeCloudProvider(vec)
        parser = IntentParser(
            geometric_bridge=geom_bridge,
            embedding_provider=provider,
            cloud_bridge=cloud_bridge,
        )

        prompt = "Analyze epistemological warrant and empirical verification"
        state = PipelineState(raw_input=prompt)
        parser.execute(state)

        assert state.partial_coordinate is not None
        assert state.partial_coordinate["ethics"] is not None
        assert state.partial_coordinate["ethics"]["weight"] > 0.9
        assert state.partial_coordinate["ethics"]["weight"] == max(
            entry["weight"]
            for entry in state.partial_coordinate.values()
            if entry is not None
        )
        assert state.partial_coordinate["ethics"]["x"] == GRID_SIZE - 1
        # Unrelated faces with below-cut relevance and neutral confidence stay None for Stage 2
        assert state.partial_coordinate["ontology"] is None

        # Without the provider, default local path prioritizes epistemology instead
        local_only = IntentParser(geometric_bridge=geom_bridge)
        local_state = PipelineState(raw_input=prompt)
        local_only.execute(local_state)
        assert local_state.partial_coordinate["epistemology"] is not None
        assert local_state.partial_coordinate != state.partial_coordinate

    def test_cloud_embedding_fallback_on_none_and_exception(self):
        geom_bridge = GeometricBridge()
        geom_bridge.load()
        cloud_bridge = _build_orthogonal_cloud_bridge(dims=32)
        provider = _FakeCloudProvider(np.zeros(32, dtype=np.float32))
        parser = IntentParser(
            geometric_bridge=geom_bridge,
            embedding_provider=provider,
            cloud_bridge=cloud_bridge,
        )
        local_only = IntentParser(geometric_bridge=geom_bridge)

        prompt = "Analyze epistemological warrant and empirical verification"
        expected_state = PipelineState(raw_input=prompt)
        local_only.execute(expected_state)

        with mock.patch.object(provider, "embed_text", return_value=None):
            s1 = PipelineState(raw_input=prompt)
            parser.execute(s1)
            assert s1.partial_coordinate == expected_state.partial_coordinate

        with mock.patch.object(provider, "embed_text", side_effect=RuntimeError("Socket error")):
            s2 = PipelineState(raw_input=prompt)
            parser.execute(s2)
            assert s2.partial_coordinate == expected_state.partial_coordinate

    def test_pipeline_runner_wiring_with_fake_provider_vs_default(self, graph_components):
        graph, query, tfidf_cache = graph_components
        prompt = "Analyze epistemological warrant and empirical verification"

        default_runner = PipelineRunner(graph, query, None, tfidf_cache)
        default_basis = default_runner.run(prompt)

        cloud_bridge = _build_orthogonal_cloud_bridge(dims=32)
        vec = np.zeros(32, dtype=np.float32)
        vec[ALL_FACES.index("ethics")] = 0.8
        vec[12] = 0.6
        vec = vec / np.linalg.norm(vec)

        cloud_runner = PipelineRunner(
            graph,
            query,
            None,
            tfidf_cache,
            embedding_provider=_FakeCloudProvider(vec),
            cloud_bridge=cloud_bridge,
        )
        cloud_basis = cloud_runner.run(prompt)

        assert cloud_basis["coordinate"]["ethics"]["weight"] > default_basis["coordinate"]["ethics"]["weight"]
        assert cloud_basis["coordinate"] != default_basis["coordinate"]
        # Cloud path sets raw_score from CloudSemanticBridge and leaves per-token grounds empty
        expected_raw = cloud_bridge.face_relevance(vec)
        for face in ALL_FACES:
            assert cloud_basis["coordinate"][face]["grounds"] == []
            assert cloud_basis["coordinate"][face]["raw_score"] == pytest.approx(
                round(float(expected_raw[face]), 4)
            )
            # The local baseline does not describe cloud scores.
            assert cloud_basis["coordinate"][face]["baseline"] is None
            assert cloud_basis["coordinate"][face]["above_baseline"] is None
        assert cloud_basis["coordinate"]["ethics"]["raw_score"] != default_basis["coordinate"]["ethics"]["raw_score"]

    def test_pipeline_runner_init_does_not_calibrate_cloud_eagerly(self, graph_components):
        graph, query, tfidf_cache = graph_components
        calls = 0

        class _CountingProvider(BaseEmbeddingProvider):
            @property
            def provider_name(self) -> str:
                return "counting-cloud"

            @property
            def model_name(self) -> str:
                return "counting-v1"

            @property
            def dimensions(self) -> int:
                return 32

            def is_available(self) -> bool:
                return True

            def embed_text(self, text: str) -> np.ndarray | None:
                nonlocal calls
                calls += 1
                return np.ones(32, dtype=np.float32) / np.sqrt(32.0)

        runner = PipelineRunner(
            graph,
            query,
            None,
            tfidf_cache,
            embedding_provider=_CountingProvider(),
        )
        assert calls == 0
        assert runner._cloud_bridge is not None
        assert not runner._cloud_bridge.is_loaded
