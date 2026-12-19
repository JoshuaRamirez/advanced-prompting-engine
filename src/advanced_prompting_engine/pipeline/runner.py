"""Pipeline Runner — orchestrates all 8 stages in sequence.

Authoritative source: CONSTRUCT-v2.md (8-stage forward pass),
ADR-015 (Pluggable Cloud Vector Embeddings).
Ensures caches are valid before pipeline run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from advanced_prompting_engine.graph.schema import PipelineState
from advanced_prompting_engine.math.cloud_bridge import CloudSemanticBridge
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
        self._bridge = geometric_bridge

        # Initialize embedding provider (defaults to LocalEmbeddingProvider)
        if embedding_provider is None:
            self._embedding_provider = get_embedding_provider()
        else:
            self._embedding_provider = embedding_provider

        # Load local disk cloud anchors only if present; lazy calibration happens
        # on the first cloud request inside IntentParser rather than at startup.
        if cloud_bridge is None:
            if self._embedding_provider.provider_name != "local":
                self._cloud_bridge = CloudSemanticBridge()
                self._cloud_bridge.load(
                    provider=self._embedding_provider.provider_name,
                    dimensions=self._embedding_provider.dimensions,
                    model=self._embedding_provider.model_name,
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

        basis = state.construction_basis
        self._attach_grounds(basis, raw_input, state=state)
        return basis

    def _attach_grounds(
        self,
        basis: dict | None,
        raw_input: str | dict,
        state: PipelineState | None = None,
    ) -> None:
        """Give each face of the coordinate the words for and against it, its raw score and baseline.

        ``grounds`` is the same list ``read_lean`` gives: the prompt words that
        pull the face's relevance up, strongest first, each with its ``pull``.
        ``against`` is ``read_lean``'s list of the words that pull it down,
        strongest first, each with a negative ``pull``.
        A pre-formed coordinate or a cloud-embedded prompt has no per-token
        pulls, so its faces get empty lists; on the cloud path ``raw_score``
        comes from the cloud bridge's discriminative relevance.
        ``baseline`` and ``above_baseline`` are ``read_lean``'s: the score the
        face earns from words that say nothing about it, and ``raw_score``
        less that. They are None where ``raw_score`` is None, and on the
        cloud path, whose scores the local baseline does not describe.
        """
        coordinate = (basis or {}).get("coordinate")
        if not coordinate:
            return

        if state is not None and state.embedding_source == "cloud":
            raw = state.raw_scores or {}
            for face, entry in coordinate.items():
                if isinstance(entry, dict):
                    entry["grounds"] = []
                    entry["against"] = []
                    entry["raw_score"] = round(float(raw.get(face, 0.0)), 4)
                    entry["baseline"] = None
                    entry["above_baseline"] = None
            return

        grounds: dict[str, list[dict]] = {}
        against: dict[str, list[dict]] = {}
        raw_local: dict[str, float] | None = None
        if isinstance(raw_input, str) and raw_input.strip():
            tokens = self._stages[0]._tokenize(raw_input.strip())
            grounds = self._bridge.face_grounds(tokens) if tokens else {}
            against = self._bridge.face_against(tokens) if tokens else {}
            raw_local = self._bridge.face_relevance(tokens) if tokens else {}
        baseline = self._bridge.face_baseline() if raw_local is not None else {}
        for face, entry in coordinate.items():
            if isinstance(entry, dict):
                entry["grounds"] = list(grounds.get(face, []))
                entry["against"] = list(against.get(face, []))
                # The face's relevance before the within-prompt rescale, as
                # read_lean's ``raw_score``; None for a pre-formed coordinate.
                entry["raw_score"] = (
                    None if raw_local is None else round(float(raw_local.get(face, 0.0)), 4)
                )
                if raw_local is None:
                    entry["baseline"] = None
                    entry["above_baseline"] = None
                else:
                    b = float(baseline.get(face, 0.0))
                    entry["baseline"] = round(b, 4)
                    entry["above_baseline"] = round(float(raw_local.get(face, 0.0)) - b, 4)
