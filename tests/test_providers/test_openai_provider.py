"""Tests for OpenAI cloud embedding provider (mocked SDK, lazy extra check)."""

import sys
import types
from unittest import mock

import numpy as np
import pytest

from advanced_prompting_engine.providers.openai import OpenAIEmbeddingProvider


class TestOpenAIEmbeddingProvider:
    def test_availability(self):
        assert not OpenAIEmbeddingProvider(api_key=None).is_available()
        assert not OpenAIEmbeddingProvider(api_key="   ").is_available()

        p = OpenAIEmbeddingProvider(api_key="sk-test-key")
        assert p.is_available()
        assert p.provider_name == "openai"
        assert p.model_name == "text-embedding-3-large"
        assert p.dimensions == 3072

    def test_empty_string_returns_none_without_calling_sdk(self):
        p = OpenAIEmbeddingProvider(api_key="sk-test-key")
        assert p.embed_text("") is None
        assert p.embed_text("   ") is None

    def test_missing_extra_raises_clear_error_on_embed(self):
        p = OpenAIEmbeddingProvider(api_key="sk-test-key")
        with mock.patch.dict(sys.modules, {"openai": None}):
            with pytest.raises(ImportError, match=r"advanced-prompting-engine\[openai\]"):
                p.embed_text("Design an ethical framework")

    def test_successful_embedding(self):
        mock_item = types.SimpleNamespace(embedding=[0.1] * 3072)
        mock_response = types.SimpleNamespace(data=[mock_item])
        mock_client = mock.MagicMock()
        mock_client.embeddings.create.return_value = mock_response

        fake_openai = types.ModuleType("openai")
        fake_openai.OpenAI = mock.MagicMock(return_value=mock_client)

        p = OpenAIEmbeddingProvider(api_key="sk-test-key", dimensions=3072)
        with mock.patch.dict(sys.modules, {"openai": fake_openai}):
            vec = p.embed_text("Design an ethical framework")

        assert vec is not None
        assert isinstance(vec, np.ndarray)
        assert vec.shape == (3072,)
        assert vec.dtype == np.float32
        assert np.isclose(np.linalg.norm(vec), 1.0)
        mock_client.embeddings.create.assert_called_once_with(
            input="Design an ethical framework",
            model="text-embedding-3-large",
            encoding_format="float",
            dimensions=3072,
        )

    def test_api_error_graceful_fallback(self):
        mock_client = mock.MagicMock()
        mock_client.embeddings.create.side_effect = RuntimeError("API failure")

        p = OpenAIEmbeddingProvider(api_key="sk-test-key", client=mock_client)
        assert p.embed_text("Test prompt") is None
