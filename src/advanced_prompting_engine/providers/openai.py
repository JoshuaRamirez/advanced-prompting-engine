"""OpenAI cloud embedding provider using the optional ``openai`` extra.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
The ``openai`` SDK is imported lazily only when this provider is selected.
"""

from __future__ import annotations

import importlib
import logging
from typing import Any

import numpy as np

from advanced_prompting_engine.providers.base import (
    BaseEmbeddingProvider,
    normalize_embedding,
)

logger = logging.getLogger(__name__)


def _import_openai() -> Any:
    """Lazily import the optional ``openai`` SDK or raise a clear install error."""
    try:
        return importlib.import_module("openai")
    except ImportError as exc:
        raise ImportError(
            "OpenAI embeddings require the optional 'openai' extra. "
            "Install it with: pip install 'advanced-prompting-engine[openai]'"
        ) from exc


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """Embeds text via OpenAI's Embeddings API (text-embedding-3-large / small)."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "text-embedding-3-large",
        dimensions: int = 3072,
        timeout: float = 5.0,
        client: Any = None,
    ):
        self._api_key = api_key
        self._model = model
        self._dimensions = dimensions
        self._timeout = timeout
        self._client = client

    @staticmethod
    def ensure_installed() -> Any:
        """Ensure the optional ``openai`` extra is installed."""
        return _import_openai()

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def is_available(self) -> bool:
        return bool(self._api_key and self._api_key.strip())

    def _get_client(self) -> Any:
        if self._client is None:
            openai_mod = _import_openai()
            self._client = openai_mod.OpenAI(
                api_key=self._api_key,
                timeout=self._timeout,
            )
        return self._client

    def embed_text(self, text: str) -> np.ndarray | None:
        """Embed text using the OpenAI SDK."""
        if not self.is_available():
            logger.debug("OpenAI provider unavailable: API key not set")
            return None

        clean_text = text.strip()
        if not clean_text:
            return None

        client = self._get_client()

        kwargs: dict[str, Any] = {
            "input": clean_text,
            "model": self._model,
            "encoding_format": "float",
        }
        if "text-embedding-3" in self._model:
            kwargs["dimensions"] = self._dimensions

        try:
            response = client.embeddings.create(**kwargs)
            emb_data = getattr(response, "data", None) or []
            if not emb_data:
                logger.warning("OpenAI response contained no embedding data")
                return None

            raw_vec = getattr(emb_data[0], "embedding", None)
            return normalize_embedding(raw_vec)
        except Exception as exc:
            logger.warning("OpenAI embedding error (%s): %s", type(exc).__name__, exc)
            return None
