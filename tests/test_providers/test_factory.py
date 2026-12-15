"""Tests for provider factory resolution, lazy imports, and missing-extra errors."""

import sys
import types
from unittest import mock

import pytest

from advanced_prompting_engine.providers.config import EmbeddingConfig
from advanced_prompting_engine.providers.factory import get_embedding_provider
from advanced_prompting_engine.providers.gemini import GeminiEmbeddingProvider
from advanced_prompting_engine.providers.local import LocalEmbeddingProvider
from advanced_prompting_engine.providers.openai import OpenAIEmbeddingProvider


class TestProviderFactory:
    def test_default_returns_local_without_importing_cloud_sdks(self):
        config = EmbeddingConfig(provider="local")
        with mock.patch.dict(sys.modules, {"openai": None, "google.genai": None}):
            provider = get_embedding_provider(config)
        assert isinstance(provider, LocalEmbeddingProvider)
        assert provider.provider_name == "local"

    def test_openai_missing_extra_raises_clear_error(self):
        config = EmbeddingConfig(provider="openai", openai_api_key="sk-test-valid")
        with mock.patch.dict(sys.modules, {"openai": None}):
            with pytest.raises(ImportError, match=r"advanced-prompting-engine\[openai\]"):
                get_embedding_provider(config)

    def test_gemini_missing_extra_raises_clear_error(self):
        config = EmbeddingConfig(provider="gemini", gemini_api_key="AIzaSyValid")
        with mock.patch.dict(sys.modules, {"google.genai": None, "google.genai.types": None}):
            with pytest.raises(ImportError, match=r"advanced-prompting-engine\[gemini\]"):
                get_embedding_provider(config)

    def test_openai_configured_with_extra_installed(self):
        fake_openai = types.ModuleType("openai")
        config = EmbeddingConfig(provider="openai", openai_api_key="sk-test-valid")
        with mock.patch.dict(sys.modules, {"openai": fake_openai}):
            provider = get_embedding_provider(config)
        assert isinstance(provider, OpenAIEmbeddingProvider)
        assert provider.provider_name == "openai"

    def test_openai_missing_key_falls_back_to_local(self):
        fake_openai = types.ModuleType("openai")
        config = EmbeddingConfig(provider="openai", openai_api_key=None)
        with mock.patch.dict(sys.modules, {"openai": fake_openai}):
            provider = get_embedding_provider(config)
        assert isinstance(provider, LocalEmbeddingProvider)

    def test_gemini_configured_with_extra_installed(self):
        fake_google = types.ModuleType("google")
        fake_genai = types.ModuleType("google.genai")
        fake_types = types.ModuleType("google.genai.types")
        config = EmbeddingConfig(provider="gemini", gemini_api_key="AIzaSyValid")
        with mock.patch.dict(
            sys.modules,
            {
                "google": fake_google,
                "google.genai": fake_genai,
                "google.genai.types": fake_types,
            },
        ):
            provider = get_embedding_provider(config)
        assert isinstance(provider, GeminiEmbeddingProvider)
        assert provider.provider_name == "gemini"

    def test_gemini_missing_key_falls_back_to_local(self):
        fake_google = types.ModuleType("google")
        fake_genai = types.ModuleType("google.genai")
        fake_types = types.ModuleType("google.genai.types")
        config = EmbeddingConfig(provider="gemini", gemini_api_key=None)
        with mock.patch.dict(
            sys.modules,
            {
                "google": fake_google,
                "google.genai": fake_genai,
                "google.genai.types": fake_types,
            },
        ):
            provider = get_embedding_provider(config)
        assert isinstance(provider, LocalEmbeddingProvider)
