"""Cloud semantic bridge — projects live cloud embedding vectors onto the 12-face manifold.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
Zero runtime ML dependencies — pure numpy vector projections.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from advanced_prompting_engine.graph.schema import (
    ALL_FACES,
    DOMAIN_REPLACEMENTS,
    FACE_DEFINITIONS,
    FACE_PHASES,
)

if TYPE_CHECKING:
    from advanced_prompting_engine.providers.base import BaseEmbeddingProvider

logger = logging.getLogger(__name__)

# Process-lifetime memoization of failed lazy anchor calibrations so a single
# unreachable or failing provider does not retry 63 calls on every request.
_FAILED_CALIBRATIONS: set[tuple[str, str, int]] = set()


def reset_failed_calibrations() -> None:
    """Clear remembered calibration failures (intended for tests)."""
    _FAILED_CALIBRATIONS.clear()

# Curated pole synonyms for axis pole anchor construction.
POLE_SYNONYMS: dict[str, list[str]] = {
    "particular": ["specific", "individual", "concrete", "singular", "instance"],
    "universal": ["general", "abstract", "comprehensive", "global", "total"],
    "static": ["fixed", "stable", "stationary", "unchanging", "permanent"],
    "dynamic": ["changing", "moving", "fluid", "evolving", "active"],
    "empirical": ["observed", "experimental", "measured", "evidence", "data"],
    "rational": ["logical", "reasoned", "deductive", "theoretical", "formal"],
    "certain": ["definite", "assured", "confident", "established", "proven"],
    "provisional": ["tentative", "temporary", "conditional", "preliminary", "revisable"],
    "absolute": ["unconditional", "invariant", "inherent", "intrinsic", "categorical"],
    "relative": ["conditional", "comparative", "dependent", "variable", "proportional"],
    "quantitative": ["measurable", "numerical", "counted", "metric", "statistical"],
    "qualitative": ["descriptive", "interpretive", "narrative", "textured", "nuanced"],
    "immediate": ["proximate", "near", "tactical", "urgent", "pressing"],
    "ultimate": ["destiny", "culmination", "telos", "paramount", "supreme"],
    "intentional": ["deliberate", "purposeful", "willed", "motivated", "purposive"],
    "emergent": ["spontaneous", "arising", "unplanned", "organic", "serendipitous"],
    "objective": ["external", "observable", "measurable", "public", "factual"],
    "subjective": ["internal", "personal", "felt", "experienced", "private"],
    "surface": ["apparent", "visible", "shallow", "exterior", "obvious"],
    "deep": ["hidden", "underlying", "profound", "interior", "latent"],
    "deontological": ["duty", "obligation", "principle", "commandment", "rights"],
    "consequential": ["welfare", "happiness", "suffering", "harm", "benefit"],
    "agent": ["character", "virtue", "conscience", "integrity", "moral"],
    "act": ["deed", "conduct", "wrongdoing", "transgression", "sin"],
    "autonomous": ["intrinsic", "pure", "self-contained", "formalist", "disinterested"],
    "contextual": ["cultural", "historical", "situated", "institutional", "social"],
    "sensory": ["perceptual", "beautiful", "visual", "auditory", "tactile"],
    "conceptual": ["artistic", "creative", "imaginative", "symbolic", "expressive"],
    "individual": ["solo", "singular", "alone", "solitary", "unilateral"],
    "coordinated": ["collaborative", "collective", "organized", "synchronized", "joint"],
    "reactive": ["responsive", "defensive", "adapting", "following", "passive"],
    "proactive": ["initiating", "anticipating", "planning", "leading", "forward"],
    "analytic": ["decomposing", "separating", "reductive", "dissecting", "breaking"],
    "synthetic": ["combining", "integrating", "composing", "assembling", "unifying"],
    "deductive": ["deriving", "inferring", "concluding", "applying", "formal"],
    "inductive": ["generalizing", "observing", "pattern", "discovering", "empirical"],
    "explicit": ["stated", "overt", "direct", "clear", "declared"],
    "implicit": ["unstated", "implied", "indirect", "hidden", "tacit"],
    "syntactic": ["structural", "formal", "grammatical", "rule", "pattern"],
    "semantic": ["meaningful", "interpreted", "significant", "content", "sense"],
    "literal": ["exact", "verbatim", "plain", "direct", "straightforward"],
    "figurative": ["metaphorical", "symbolic", "allegorical", "poetic"],
    "author": ["creator", "writer", "original", "intended", "source"],
    "reader": ["audience", "interpreter", "reception", "response"],
    "systematic": ["methodical", "ordered", "structured", "algorithmic", "rigorous"],
    "intuitive": ["instinctive", "gut", "natural", "spontaneous", "informal"],
    "conservative": ["cautious", "safe", "careful", "traditional", "stable"],
    "exploratory": ["adventurous", "experimental", "innovative", "searching", "bold"],
}

PHASE_NAMES: list[str] = ["comprehension", "evaluation", "application"]

PHASE_TEXTS: list[str] = [
    "Comprehension: foundational ontological, epistemological, axiological, and teleological inquiry.",
    "Evaluation: ethical judgment, aesthetic perception, and critical value assessment.",
    "Application: praxeological action, methodological rigor, semiotic expression, and heuristics.",
]


def build_face_texts() -> dict[str, str]:
    """Assemble descriptive anchor text for each of the 12 Construct faces."""
    texts: dict[str, str] = {}
    for face in ALL_FACES:
        defn = FACE_DEFINITIONS[face]
        x_low = defn["x_axis_low"]
        x_high = defn["x_axis_high"]
        y_low = defn["y_axis_low"]
        y_high = defn["y_axis_high"]
        core_q = defn["core_question"]
        domain = DOMAIN_REPLACEMENTS.get(face, face)

        syn_x_l = " ".join(POLE_SYNONYMS.get(x_low.lower(), []))
        syn_x_h = " ".join(POLE_SYNONYMS.get(x_high.lower(), []))
        syn_y_l = " ".join(POLE_SYNONYMS.get(y_low.lower(), []))
        syn_y_h = " ".join(POLE_SYNONYMS.get(y_high.lower(), []))

        texts[face] = (
            f"{face.capitalize()}: {domain}. {core_q} "
            f"Spectrums: {x_low} ({syn_x_l}) versus {x_high} ({syn_x_h}), "
            f"and {y_low} ({syn_y_l}) versus {y_high} ({syn_y_h})."
        )
    return texts


def build_axis_texts() -> list[tuple[str, str, str]]:
    """Assemble low and high pole anchor texts for all 24 axes."""
    axis_pairs: list[tuple[str, str, str]] = []
    for face in ALL_FACES:
        defn = FACE_DEFINITIONS[face]
        for axis_name, low_key, high_key in [
            ("x", "x_axis_low", "x_axis_high"),
            ("y", "y_axis_low", "y_axis_high"),
        ]:
            low_label = defn[low_key]
            high_label = defn[high_key]
            low_syns = ", ".join(POLE_SYNONYMS.get(low_label.lower(), [low_label]))
            high_syns = ", ".join(POLE_SYNONYMS.get(high_label.lower(), [high_label]))

            low_text = f"{face} {axis_name}-axis low pole: {low_label}. Related terms: {low_syns}."
            high_text = f"{face} {axis_name}-axis high pole: {high_label}. Related terms: {high_syns}."
            axis_pairs.append((f"{face}_{axis_name}", low_text, high_text))
    return axis_pairs


def _slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", value).strip("_")


def default_cache_dir() -> Path:
    """Return user cache directory for provider-calibrated cloud anchors."""
    return Path.home() / ".cache" / "advanced-prompting-engine"


def anchor_filename(provider: str, dimensions: int, model: str | None = None) -> str:
    """Build canonical filename for cached or shipped cloud anchor matrices."""
    if model:
        return f"cloud_anchors_{_slug(provider)}_{_slug(model)}_{dimensions}.npz"
    return f"cloud_anchors_{_slug(provider)}_{dimensions}.npz"


class CloudSemanticBridge:
    """Projects high-dimensional continuous embedding vectors onto the 12-face Construct."""

    def __init__(self):
        self._face_centroids: np.ndarray | None = None  # (12, D)
        self._faces: list[str] = list(ALL_FACES)
        self._axis_directions: np.ndarray | None = None  # (24, D)
        self._cal_low: np.ndarray | None = None          # (24,)
        self._cal_high: np.ndarray | None = None         # (24,)
        self._phase_centroids: np.ndarray | None = None  # (3, D)
        self._phase_names: list[str] = list(PHASE_NAMES)
        self._provider: str = ""
        self._dimensions: int = 0
        self._is_loaded: bool = False

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    @property
    def provider(self) -> str:
        return self._provider

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def has_phase_data(self) -> bool:
        return self._phase_centroids is not None

    @classmethod
    def from_arrays(
        cls,
        *,
        face_centroids: np.ndarray,
        axis_directions: np.ndarray,
        cal_low: np.ndarray,
        cal_high: np.ndarray,
        phase_centroids: np.ndarray | None = None,
        faces: list[str] | None = None,
        phase_names: list[str] | None = None,
        provider: str = "custom",
    ) -> CloudSemanticBridge:
        """Construct a loaded bridge directly from pre-computed numpy arrays."""
        bridge = cls()
        bridge._face_centroids = np.asarray(face_centroids, dtype=np.float32)
        bridge._axis_directions = np.asarray(axis_directions, dtype=np.float32)
        bridge._cal_low = np.asarray(cal_low, dtype=np.float32)
        bridge._cal_high = np.asarray(cal_high, dtype=np.float32)
        if phase_centroids is not None:
            bridge._phase_centroids = np.asarray(phase_centroids, dtype=np.float32)
        if faces is not None:
            bridge._faces = list(faces)
        if phase_names is not None:
            bridge._phase_names = list(phase_names)
        bridge._provider = provider
        bridge._dimensions = int(bridge._face_centroids.shape[1])
        bridge._is_loaded = True
        return bridge

    def load(
        self,
        provider: str = "openai",
        dimensions: int = 3072,
        model: str | None = None,
        data_dir: Path | None = None,
    ) -> bool:
        """Load pre-computed cloud anchor matrices for the specified provider and dimension."""
        search_dirs = (
            [Path(data_dir)]
            if data_dir is not None
            else [
                Path(__file__).resolve().parent.parent / "data",
                default_cache_dir(),
            ]
        )

        if model is not None:
            candidate_names = [anchor_filename(provider, dimensions, model=model)]
        else:
            candidate_names = [
                anchor_filename(provider, dimensions),
                f"cloud_anchors_{_slug(provider)}.npz",
            ]

        for directory in search_dirs:
            for filename in candidate_names:
                cand = directory / filename
                if not cand.exists():
                    continue
                if self._load_file(cand, provider=provider, expected_dimensions=dimensions):
                    return True

        logger.debug("Cloud anchor file not found for provider %s (%dd)", provider, dimensions)
        self._is_loaded = False
        return False

    def _load_file(self, npz_path: Path, provider: str, expected_dimensions: int) -> bool:
        try:
            with np.load(str(npz_path)) as npz:
                face_centroids = npz["face_centroids"].astype(np.float32)
                axis_directions = npz["axis_directions"].astype(np.float32)
                cal_low = npz["cal_low"].astype(np.float32)
                cal_high = npz["cal_high"].astype(np.float32)
                if face_centroids.ndim != 2 or face_centroids.shape[0] != len(ALL_FACES):
                    return False
                if expected_dimensions and face_centroids.shape[1] != expected_dimensions:
                    return False
                if axis_directions.shape != (len(ALL_FACES) * 2, face_centroids.shape[1]):
                    return False

                self._face_centroids = face_centroids
                self._axis_directions = axis_directions
                self._cal_low = cal_low
                self._cal_high = cal_high
                if "faces" in npz:
                    self._faces = [str(f) for f in npz["faces"]]
                if "phase_centroids" in npz:
                    self._phase_centroids = npz["phase_centroids"].astype(np.float32)
                if "phase_names" in npz:
                    self._phase_names = [str(p) for p in npz["phase_names"]]

            self._provider = provider
            self._dimensions = int(self._face_centroids.shape[1])
            self._is_loaded = True
            logger.info("Loaded cloud anchors for %s (%dd)", provider, self._dimensions)
            return True
        except Exception as exc:
            logger.warning("Failed to load cloud anchor file %s: %s", npz_path, exc)
            self._is_loaded = False
            return False

    def build_from_provider(
        self,
        provider: BaseEmbeddingProvider,
        cache_dir: Path | None = None,
    ) -> bool:
        """Calibrate cloud anchor matrices directly from an active embedding provider."""
        if not provider.is_available():
            return False

        face_texts = build_face_texts()
        face_vecs: list[np.ndarray] = []
        for face in ALL_FACES:
            vec = provider.embed_text(face_texts[face])
            if vec is None:
                return False
            face_vecs.append(vec)
        face_centroids = np.stack(face_vecs).astype(np.float32)
        dims = int(face_centroids.shape[1])

        axis_directions: list[np.ndarray] = []
        cal_low_list: list[float] = []
        cal_high_list: list[float] = []
        for _, low_text, high_text in build_axis_texts():
            low_vec = provider.embed_text(low_text)
            high_vec = provider.embed_text(high_text)
            if low_vec is None or high_vec is None:
                return False

            diff = high_vec - low_vec
            norm = float(np.linalg.norm(diff))
            direction = (
                (diff / norm).astype(np.float32)
                if norm > 1e-9
                else np.zeros(dims, dtype=np.float32)
            )
            axis_directions.append(direction)
            cal_low_list.append(float(np.dot(low_vec, direction)))
            cal_high_list.append(float(np.dot(high_vec, direction)))

        phase_vecs: list[np.ndarray] = []
        for pt in PHASE_TEXTS:
            pv = provider.embed_text(pt)
            if pv is None:
                return False
            phase_vecs.append(pv)
        phase_centroids = np.stack(phase_vecs).astype(np.float32)

        self._face_centroids = face_centroids
        self._axis_directions = np.stack(axis_directions).astype(np.float32)
        self._cal_low = np.array(cal_low_list, dtype=np.float32)
        self._cal_high = np.array(cal_high_list, dtype=np.float32)
        self._phase_centroids = phase_centroids
        self._faces = list(ALL_FACES)
        self._phase_names = list(PHASE_NAMES)
        self._provider = provider.provider_name
        self._dimensions = dims
        self._is_loaded = True

        if cache_dir is not None:
            try:
                cache_dir.mkdir(parents=True, exist_ok=True)
                out_path = cache_dir / anchor_filename(
                    provider.provider_name,
                    dims,
                    model=provider.model_name,
                )
                self.save(out_path)
            except OSError as exc:
                logger.debug("Could not cache cloud anchors: %s", exc)

        return True

    def ensure_loaded_for_provider(
        self,
        provider: BaseEmbeddingProvider,
        cache_dir: Path | None = None,
    ) -> bool:
        """Load prebuilt anchors or lazily calibrate once per process lifetime."""
        if self._is_loaded:
            return True

        key = (provider.provider_name, provider.model_name, provider.dimensions)
        if key in _FAILED_CALIBRATIONS:
            return False

        if self.load(
            provider=provider.provider_name,
            dimensions=provider.dimensions,
            model=provider.model_name,
            data_dir=cache_dir,
        ):
            return True

        if not provider.is_available():
            return False

        ok = False
        try:
            ok = self.build_from_provider(provider, cache_dir=cache_dir)
        except Exception as exc:
            logger.warning("Lazy cloud anchor calibration failed (%s): %s", type(exc).__name__, exc)
            ok = False

        if not ok:
            _FAILED_CALIBRATIONS.add(key)
        return ok

    def save(self, npz_path: Path) -> None:
        """Persist calibrated cloud anchor arrays to an ``.npz`` archive."""
        if not self._is_loaded or self._face_centroids is None or self._axis_directions is None:
            raise ValueError("CloudSemanticBridge has no loaded anchors to save")
        payload: dict[str, np.ndarray] = {
            "face_centroids": self._face_centroids,
            "axis_directions": self._axis_directions,
            "cal_low": self._cal_low if self._cal_low is not None else np.full(24, -0.35, dtype=np.float32),
            "cal_high": self._cal_high if self._cal_high is not None else np.full(24, 0.35, dtype=np.float32),
            "faces": np.array(self._faces),
            "phase_names": np.array(self._phase_names),
        }
        if self._phase_centroids is not None:
            payload["phase_centroids"] = self._phase_centroids
        np.savez_compressed(npz_path, **payload)

    def face_relevance(self, intent_vector: np.ndarray) -> dict[str, float]:
        """Compute discriminative face similarity from a normalized intent vector."""
        if not self._is_loaded or self._face_centroids is None:
            return {f: 0.0 for f in self._faces}

        raw_sim = np.dot(self._face_centroids, intent_vector)
        mean_sim = float(np.mean(raw_sim))
        disc_sim = raw_sim - mean_sim

        return {face: float(disc_sim[i]) for i, face in enumerate(self._faces)}

    def phase_weighting(self, intent_vector: np.ndarray) -> dict[str, float]:
        """Compute phase-aware face weighting from phase centroids."""
        if not self._is_loaded or self._phase_centroids is None:
            return {f: 0.5 for f in ALL_FACES}

        raw_sim = np.dot(self._phase_centroids, intent_vector)
        min_s = float(np.min(raw_sim))
        max_s = float(np.max(raw_sim))
        spread = max_s - min_s

        if spread > 1e-9:
            norm_phase = (raw_sim - min_s) / spread
        else:
            norm_phase = np.array([0.5, 0.5, 0.5], dtype=np.float32)

        phase_map = {name: float(norm_phase[i]) for i, name in enumerate(self._phase_names)}

        return {
            face: phase_map.get(FACE_PHASES.get(face, "comprehension"), 0.5)
            for face in ALL_FACES
        }

    def axis_projection(self, intent_vector: np.ndarray, face: str, axis: str) -> tuple[float, float]:
        """Project intent vector onto high-pole/low-pole axis direction.

        Returns:
            (scalar_in_0_1, confidence_in_0_1)
        """
        if not self._is_loaded or self._axis_directions is None:
            return (0.5, 0.0)

        try:
            face_idx = self._faces.index(face)
        except ValueError:
            return (0.5, 0.0)

        axis_offset = 0 if axis == "x" else 1
        axis_idx = face_idx * 2 + axis_offset

        direction = self._axis_directions[axis_idx]
        cal_low = float(self._cal_low[axis_idx]) if self._cal_low is not None else -0.3
        cal_high = float(self._cal_high[axis_idx]) if self._cal_high is not None else 0.3

        proj = float(np.dot(direction, intent_vector))
        span = cal_high - cal_low

        if span > 1e-9:
            scalar = (proj - cal_low) / span
        else:
            scalar = 0.5

        clamped_scalar = max(0.0, min(1.0, scalar))
        confidence = min(1.0, abs(clamped_scalar - 0.5) * 2.0)

        return (clamped_scalar, confidence)
