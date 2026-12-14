"""Pipeline Runner — orchestrates all 8 stages in sequence.

Authoritative source: CONSTRUCT-v2.md (8-stage forward pass),
ADR-015 (Pluggable Cloud Vector Embeddings).
Ensures caches are valid before pipeline run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from advanced_prompting_engine.graph.schema import PipelineState
from advanced_prompting_engine.math.cloud_bridge import (
    CloudSemanticBridge,
    default_cache_dir,
)
from advanced_prompting_engine.math.semantic import GeometricBridge
from advanced_prompting_engine.pipeline.construction_bridge import ConstructionBridge
from advanced_prompting_engine.pipeline.construct_resolver import ConstructResolver
from advanced_prompting_engine.pipeline.coordinate_resolver import CoordinateResolver
from advanced_prompting_engine.pipeline.intent_parser import IntentParser
from advanced_prompting_engine.pipeline.nexus_gem_analyzer import NexusGemAnalyzer
from advanced_prompting_engine.pipeline.position_computer import PositionComputer
from advanced_prompting_engine.pipeline.spoke_analyzer import SpokeAnalyzer
from advanced_prompting_engine.pipeline.tension_analyzer import TensionAnalyzer
from advanced_prompting_engine.providers.factory import get_embedding_provider

if TYPE_CHECKING:
    from advanced_prompting_engine.providers.base import BaseEmbeddingProvider


class PipelineRunner:
    """Runs the 8-stage pipeline: intent -> construction basis."""

    def __init__(
        self,
        graph,
        query_layer,
        embedding_cache,
        tfidf_cache,
        centrality_cache=None,
        embedding_provider: BaseEmbeddingProvider | None = None,
        cloud_bridge: CloudSemanticBridge | None = None,
    ):
        self._graph = graph
        self._embedding_cache = embedding_cache
        self._tfidf_cache = tfidf_cache
        self._centrality_cache = centrality_cache

        # Initialize local geometric bridge (degrades gracefully if artifacts missing)
        geometric_bridge = GeometricBridge()
        geometric_bridge.load()

        # Initialize embedding provider (defaults to LocalEmbeddingProvider)
        if embedding_provider is None:
            self._embedding_provider = get_embedding_provider()
        else:
            self._embedding_provider = embedding_provider

        # Initialize cloud bridge when an active non-local provider is chosen
        if cloud_bridge is None:
            if self._embedding_provider.provider_name != "local":
                self._cloud_bridge = CloudSemanticBridge()
                loaded = self._cloud_bridge.load(
                    provider=self._embedding_provider.provider_name,
                    dimensions=self._embedding_provider.dimensions,
                    model=self._embedding_provider.model_name,
                )
                if not loaded and self._embedding_provider.is_available():
                    self._cloud_bridge.build_from_provider(
                        self._embedding_provider,
                        cache_dir=default_cache_dir(),
                    )
            else:
                self._cloud_bridge = None
        else:
            self._cloud_bridge = cloud_bridge

        self._stages = [
            IntentParser(
                geometric_bridge=geometric_bridge,
                embedding_provider=self._embedding_provider,
                cloud_bridge=self._cloud_bridge,
            ),                                                  # Stage 1
            CoordinateResolver(),                               # Stage 2
            PositionComputer(),                                 # Stage 3
            ConstructResolver(query_layer),                     # Stage 4
            TensionAnalyzer(graph, query_layer),                # Stage 5
            NexusGemAnalyzer(graph, query_layer),               # Stage 6
            SpokeAnalyzer(),                                    # Stage 7
            ConstructionBridge(query_layer),                    # Stage 8
        ]

    def run(self, raw_input: str | dict) -> dict:
        """Execute the full pipeline and return the construction basis."""
        # Ensure caches are valid
        if self._embedding_cache is not None:
            self._embedding_cache.ensure_valid(self._graph)
        self._tfidf_cache.ensure_valid(self._graph)
        if self._centrality_cache:
            self._centrality_cache.ensure_valid(self._graph)

        state = PipelineState(raw_input=raw_input)
        for stage in self._stages:
            stage.execute(state)

        return state.construction_basis
