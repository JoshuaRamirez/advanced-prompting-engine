"""Google Gemini cloud embedding provider using the optional ``google-genai`` extra.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
The ``google.genai`` SDK is imported lazily only when this provider is selected.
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


def _import_genai() -> tuple[Any, Any]:
    """Lazily import the optional ``google-genai`` SDK or raise a clear install error."""
    try:
        genai = importlib.import_module("google.genai")
        types = importlib.import_module("google.genai.types")
        return genai, types
    except ImportError as exc:
        raise ImportError(
            "Gemini embeddings require the optional 'gemini' extra. "
            "Install it with: pip install 'advanced-prompting-engine[gemini]'"
        ) from exc


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """Embeds text via Google's Gemini Embeddings API (``google-genai``)."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-embedding-001",
        dimensions: int = 2048,
        timeout: float = 5.0,
        client: Any = None,
    ):
        self._api_key = api_key
        self._model = model
        self._dimensions = dimensions
        self._timeout = timeout
        self._client = client

    @staticmethod
    def ensure_installed() -> tuple[Any, Any]:
        """Ensure the optional ``gemini`` extra is installed."""
        return _import_genai()

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def is_available(self) -> bool:
        return bool(self._api_key and self._api_key.strip())

    def _get_client(self) -> tuple[Any, Any]:
        genai, types = _import_genai()
        if self._client is None:
            http_options = (
                types.HttpOptions(timeout=int(self._timeout * 1000))
                if hasattr(types, "HttpOptions")
                else None
            )
            client_kwargs: dict[str, Any] = {"api_key": self._api_key}
            if http_options is not None:
                client_kwargs["http_options"] = http_options
            self._client = genai.Client(**client_kwargs)
        return self._client, types

    def embed_text(self, text: str) -> np.ndarray | None:
        """Embed text using the Google GenAI SDK."""
        if not self.is_available():
            logger.debug("Gemini provider unavailable: API key not set")
            return None

        clean_text = text.strip()
        if not clean_text:
            return None

        if self._client is not None:
            client = self._client
            try:
                types = importlib.import_module("google.genai.types")
            except ImportError:
                types = None
        else:
            client, types = self._get_client()

        config_dict: dict[str, Any] = {"task_type": "SEMANTIC_SIMILARITY"}
        if self._dimensions:
            config_dict["output_dimensionality"] = self._dimensions
        embed_config = (
            types.EmbedContentConfig(**config_dict)
            if types is not None and hasattr(types, "EmbedContentConfig")
            else config_dict
        )

        try:
            response = client.models.embed_content(
                model=self._model,
                contents=clean_text,
                config=embed_config,
            )
            embeddings = getattr(response, "embeddings", None) or []
            if not embeddings:
                logger.warning("Gemini response contained no embedding values")
                return None

            raw_vec = getattr(embeddings[0], "values", None)
            return normalize_embedding(raw_vec)
        except Exception as exc:
            logger.warning("Gemini embedding error (%s): %s", type(exc).__name__, exc)
            return None
