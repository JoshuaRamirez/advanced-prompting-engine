"""Tests for Gemini cloud embedding provider (mocked SDK, lazy extra check)."""

import sys
import types
from unittest import mock

import numpy as np
import pytest

from advanced_prompting_engine.providers.gemini import GeminiEmbeddingProvider


class TestGeminiEmbeddingProvider:
    def test_availability(self):
        assert not GeminiEmbeddingProvider(api_key=None).is_available()
        assert not GeminiEmbeddingProvider(api_key=" ").is_available()

        p = GeminiEmbeddingProvider(api_key="AIzaSyTestKey")
        assert p.is_available()
        assert p.provider_name == "gemini"
        assert p.model_name == "gemini-embedding-001"
        assert p.dimensions == 2048

    def test_empty_string_returns_none_without_calling_sdk(self):
        p = GeminiEmbeddingProvider(api_key="AIzaSyTestKey")
        assert p.embed_text("") is None
        assert p.embed_text("   ") is None

    def test_missing_extra_raises_clear_error_on_embed(self):
        p = GeminiEmbeddingProvider(api_key="AIzaSyTestKey")
        with mock.patch.dict(sys.modules, {"google.genai": None, "google.genai.types": None}):
            with pytest.raises(ImportError, match=r"advanced-prompting-engine\[gemini\]"):
                p.embed_text("Inquire into epistemic truth")

    def test_successful_embedding(self):
        mock_response = types.SimpleNamespace(
            embeddings=[types.SimpleNamespace(values=[0.05] * 2048)]
        )
        mock_client = mock.MagicMock()
        mock_client.models.embed_content.return_value = mock_response

        fake_google = types.ModuleType("google")
        fake_genai = types.ModuleType("google.genai")
        fake_genai.Client = mock.MagicMock(return_value=mock_client)
        fake_types = types.ModuleType("google.genai.types")
        fake_types.HttpOptions = lambda **kw: ("http_options", kw)
        fake_types.EmbedContentConfig = lambda **kw: ("embed_config", kw)

        p = GeminiEmbeddingProvider(api_key="AIzaSyTestKey", dimensions=2048)
        with mock.patch.dict(
            sys.modules,
            {
                "google": fake_google,
                "google.genai": fake_genai,
                "google.genai.types": fake_types,
            },
        ):
            vec = p.embed_text("Inquire into the epistemological foundations")

        assert vec is not None
        assert isinstance(vec, np.ndarray)
        assert vec.shape == (2048,)
        assert vec.dtype == np.float32
        assert np.isclose(np.linalg.norm(vec), 1.0)
        mock_client.models.embed_content.assert_called_once()

    def test_api_error_graceful_fallback(self):
        mock_client = mock.MagicMock()
        mock_client.models.embed_content.side_effect = TimeoutError("Timed out")

        p = GeminiEmbeddingProvider(api_key="AIzaSyTestKey", client=mock_client)
        assert p.embed_text("Test prompt") is None
