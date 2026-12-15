"""Abstract base class for embedding providers.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class BaseEmbeddingProvider(ABC):
    """Abstract interface for text embedding providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the unique provider identifier (e.g. 'local', 'openai', 'gemini')."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the specific model identifier being used."""
        ...

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return the output vector dimensionality (e.g. 1024, 2048, 3072)."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check whether the provider is properly configured and available."""
        ...

    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray | None:
        """Embed a natural language text string into a normalized dense float32 vector.

        Returns:
            np.ndarray of shape (dimensions,), L2-normalized (norm=1.0),
            or None if embedding failed or provider is unavailable.
        """
        ...


def normalize_embedding(raw_vec: list[float] | np.ndarray | None) -> np.ndarray | None:
    """Convert raw embedding sequence into an L2-normalized float32 vector."""
    if raw_vec is None:
        return None
    vec = np.asarray(raw_vec, dtype=np.float32)
    if vec.ndim != 1 or vec.size == 0:
        return None
    norm = float(np.linalg.norm(vec))
    if norm > 1e-9:
        vec = vec / norm
    return vec
