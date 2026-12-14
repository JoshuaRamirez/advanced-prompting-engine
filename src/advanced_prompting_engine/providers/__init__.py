"""Pluggable embedding providers subsystem.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
Cloud provider classes are exported lazily so default local execution never
touches optional provider dependencies.
"""

from __future__ import annotations

from typing import Any

from advanced_prompting_engine.providers.base import BaseEmbeddingProvider
from advanced_prompting_engine.providers.config import EmbeddingConfig
from advanced_prompting_engine.providers.factory import get_embedding_provider
from advanced_prompting_engine.providers.local import LocalEmbeddingProvider

__all__ = [
    "BaseEmbeddingProvider",
    "EmbeddingConfig",
    "GeminiEmbeddingProvider",
    "LocalEmbeddingProvider",
    "OpenAIEmbeddingProvider",
    "get_embedding_provider",
]


def __getattr__(name: str) -> Any:
    if name == "OpenAIEmbeddingProvider":
        from advanced_prompting_engine.providers.openai import OpenAIEmbeddingProvider

        return OpenAIEmbeddingProvider
    if name == "GeminiEmbeddingProvider":
        from advanced_prompting_engine.providers.gemini import GeminiEmbeddingProvider

        return GeminiEmbeddingProvider
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
