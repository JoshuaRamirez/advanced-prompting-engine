"""Configuration parser for embedding providers.

Reads configuration strictly from explicit environment variables (never
auto-loading local ``.env`` files from working directories) with safe defaults.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _parse_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _parse_float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class EmbeddingConfig:
    """Immutable configuration for text embedding providers."""

    provider: str = "local"  # 'local', 'openai', 'gemini'
    openai_api_key: str | None = None
    openai_model: str = "text-embedding-3-large"
    openai_dimensions: int = 3072
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-embedding-001"
    gemini_dimensions: int = 2048
    timeout: float = 5.0

    @classmethod
    def from_env(cls) -> EmbeddingConfig:
        """Create configuration from process environment variables."""
        provider = os.getenv("APE_EMBEDDING_PROVIDER", "local").strip().lower()
        if provider == "google":
            provider = "gemini"
        if provider not in ("local", "openai", "gemini"):
            provider = "local"

        openai_key = os.getenv("APE_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        gemini_key = (
            os.getenv("APE_GEMINI_API_KEY")
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
        )

        openai_model = os.getenv("APE_OPENAI_MODEL", "text-embedding-3-large").strip()
        gemini_model = os.getenv("APE_GEMINI_MODEL", "gemini-embedding-001").strip()

        openai_dims = _parse_int_env("APE_OPENAI_DIMENSIONS", 3072)
        gemini_dims = _parse_int_env("APE_GEMINI_DIMENSIONS", 2048)
        timeout = _parse_float_env("APE_EMBEDDING_TIMEOUT", 5.0)

        return cls(
            provider=provider,
            openai_api_key=openai_key.strip() if openai_key else None,
            openai_model=openai_model or "text-embedding-3-large",
            openai_dimensions=max(1, openai_dims),
            gemini_api_key=gemini_key.strip() if gemini_key else None,
            gemini_model=gemini_model or "gemini-embedding-001",
            gemini_dimensions=max(1, gemini_dims),
            timeout=max(0.5, timeout),
        )
