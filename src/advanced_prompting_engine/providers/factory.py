"""Factory for resolving and instantiating embedding providers.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).
"""

from __future__ import annotations

import logging

from advanced_prompting_engine.providers.base import BaseEmbeddingProvider
from advanced_prompting_engine.providers.config import EmbeddingConfig
from advanced_prompting_engine.providers.local import LocalEmbeddingProvider

logger = logging.getLogger(__name__)


def get_embedding_provider(config: EmbeddingConfig | None = None) -> BaseEmbeddingProvider:
    """Instantiate and return the configured embedding provider.

    Defaults to ``LocalEmbeddingProvider`` if unconfigured or set to ``local``.
    When a cloud provider (``openai`` or ``gemini``) is explicitly selected:
      - Lazily checks that its optional package extra is installed, raising a
        clear ``ImportError`` naming ``advanced-prompting-engine[extra]`` if not.
      - Falls back to ``LocalEmbeddingProvider`` if the API key is missing.
    """
    if config is None:
        config = EmbeddingConfig.from_env()

    if config.provider == "openai":
        from advanced_prompting_engine.providers.openai import OpenAIEmbeddingProvider

        OpenAIEmbeddingProvider.ensure_installed()
        provider = OpenAIEmbeddingProvider(
            api_key=config.openai_api_key,
            model=config.openai_model,
            dimensions=config.openai_dimensions,
            timeout=config.timeout,
        )
        if provider.is_available():
            logger.info(
                "Initialized OpenAI embedding provider (%s, %dd)",
                config.openai_model,
                config.openai_dimensions,
            )
            return provider
        logger.warning(
            "OpenAI embedding requested but API key is missing — falling back to local provider"
        )
        return LocalEmbeddingProvider()

    if config.provider == "gemini":
        from advanced_prompting_engine.providers.gemini import GeminiEmbeddingProvider

        GeminiEmbeddingProvider.ensure_installed()
        provider = GeminiEmbeddingProvider(
            api_key=config.gemini_api_key,
            model=config.gemini_model,
            dimensions=config.gemini_dimensions,
            timeout=config.timeout,
        )
        if provider.is_available():
            logger.info(
                "Initialized Gemini embedding provider (%s, %dd)",
                config.gemini_model,
                config.gemini_dimensions,
            )
            return provider
        logger.warning(
            "Gemini embedding requested but API key is missing — falling back to local provider"
        )
        return LocalEmbeddingProvider()

    return LocalEmbeddingProvider()
