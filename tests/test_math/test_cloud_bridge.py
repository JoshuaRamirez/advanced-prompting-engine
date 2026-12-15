"""Tests for the CloudSemanticBridge mathematical projections and calibration."""

import numpy as np

from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.math.cloud_bridge import (
    PHASE_NAMES,
    CloudSemanticBridge,
    reset_failed_calibrations,
)
from advanced_prompting_engine.providers.base import BaseEmbeddingProvider, normalize_embedding


class _FakeProvider(BaseEmbeddingProvider):
    def __init__(self, dims: int = 64):
        self._dims = dims
        self._rng = np.random.RandomState(17)

    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-model-1"

    @property
    def dimensions(self) -> int:
        return self._dims

    def is_available(self) -> bool:
        return True

    def embed_text(self, text: str) -> np.ndarray | None:
        vec = self._rng.randn(self._dims).astype(np.float32)
        return vec / np.linalg.norm(vec)


def _make_bridge(dims: int = 64, seed: int = 42) -> CloudSemanticBridge:
    rng = np.random.RandomState(seed)
    face_raw = rng.randn(len(ALL_FACES), dims).astype(np.float32)
    face_centroids = face_raw / np.linalg.norm(face_raw, axis=1, keepdims=True)
    axis_raw = rng.randn(len(ALL_FACES) * 2, dims).astype(np.float32)
    axis_directions = axis_raw / np.linalg.norm(axis_raw, axis=1, keepdims=True)
    phase_raw = rng.randn(len(PHASE_NAMES), dims).astype(np.float32)
    phase_centroids = phase_raw / np.linalg.norm(phase_raw, axis=1, keepdims=True)
    return CloudSemanticBridge.from_arrays(
        face_centroids=face_centroids,
        axis_directions=axis_directions,
        cal_low=np.full(len(ALL_FACES) * 2, -0.35, dtype=np.float32),
        cal_high=np.full(len(ALL_FACES) * 2, 0.35, dtype=np.float32),
        phase_centroids=phase_centroids,
        provider="fake",
    )


class TestCloudSemanticBridge:
    def test_save_and_load_roundtrip(self, tmp_path):
        bridge = _make_bridge(dims=128)
        out = tmp_path / "cloud_anchors_fake_128.npz"
        bridge.save(out)

        reloaded = CloudSemanticBridge()
        assert reloaded.load("fake", dimensions=128, data_dir=tmp_path) is True
        assert reloaded.is_loaded is True
        assert reloaded.dimensions == 128
        assert reloaded.provider == "fake"
        assert reloaded.has_phase_data is True

    def test_load_missing_provider(self, tmp_path):
        bridge = CloudSemanticBridge()
        assert bridge.load("nonexistent_provider", 999, data_dir=tmp_path) is False
        assert bridge.is_loaded is False

    def test_build_from_provider_and_cache(self, tmp_path):
        provider = _FakeProvider(dims=48)
        bridge = CloudSemanticBridge()
        assert bridge.build_from_provider(provider, cache_dir=tmp_path) is True
        assert bridge.is_loaded is True
        assert bridge.dimensions == 48

        cached = CloudSemanticBridge()
        assert cached.load("fake", dimensions=48, model="fake-model-1", data_dir=tmp_path) is True
        assert cached.dimensions == 48

    def test_face_relevance_is_zero_mean(self):
        bridge = _make_bridge(dims=64)
        vec = np.ones(64, dtype=np.float32) / np.sqrt(64.0)
        scores = bridge.face_relevance(vec)
        assert len(scores) == 12
        assert abs(sum(scores.values()) / 12.0) < 1e-5

    def test_phase_weighting_bounds(self):
        bridge = _make_bridge(dims=64)
        vec = np.ones(64, dtype=np.float32) / np.sqrt(64.0)
        phase_weights = bridge.phase_weighting(vec)
        assert len(phase_weights) == 12
        for face in ALL_FACES:
            assert 0.0 <= phase_weights[face] <= 1.0

    def test_axis_projection_neutral_vector_has_zero_confidence(self):
        dims = 32
        face_centroids = np.eye(len(ALL_FACES), dims, dtype=np.float32)
        axis_directions = np.zeros((len(ALL_FACES) * 2, dims), dtype=np.float32)
        axis_directions[:, 0] = 1.0  # orthogonal to vectors with coordinate[0] == 0

        bridge = CloudSemanticBridge.from_arrays(
            face_centroids=face_centroids,
            axis_directions=axis_directions,
            cal_low=np.full(len(ALL_FACES) * 2, -0.5, dtype=np.float32),
            cal_high=np.full(len(ALL_FACES) * 2, 0.5, dtype=np.float32),
        )
        neutral_vec = np.zeros(dims, dtype=np.float32)
        neutral_vec[1] = 1.0

        scalar, conf = bridge.axis_projection(neutral_vec, "ontology", "x")
        assert scalar == 0.5
        assert conf == 0.0

    def test_named_model_rejects_other_model_anchors_of_same_dimension(self, tmp_path):
        bridge = _make_bridge(dims=64)
        bridge.save(tmp_path / "cloud_anchors_fake_model-a_64.npz")
        bridge.save(tmp_path / "cloud_anchors_fake_64.npz")

        same_model = CloudSemanticBridge()
        assert same_model.load("fake", dimensions=64, model="model-a", data_dir=tmp_path) is True

        other_model = CloudSemanticBridge()
        assert other_model.load("fake", dimensions=64, model="model-b", data_dir=tmp_path) is False

    def test_ensure_loaded_remembers_calibration_failure_for_process_lifetime(self, tmp_path):
        reset_failed_calibrations()

        class _FailingProvider(_FakeProvider):
            def __init__(self):
                super().__init__(dims=32)
                self.calls = 0

            def embed_text(self, text: str) -> np.ndarray | None:
                self.calls += 1
                return None

        provider = _FailingProvider()
        b1 = CloudSemanticBridge()
        assert b1.ensure_loaded_for_provider(provider, cache_dir=tmp_path) is False
        assert provider.calls == 1

        b2 = CloudSemanticBridge()
        assert b2.ensure_loaded_for_provider(provider, cache_dir=tmp_path) is False
        assert provider.calls == 1
        reset_failed_calibrations()

    def test_normalize_embedding_accepts_numpy_array(self):
        vec = normalize_embedding(np.array([3.0, 4.0], dtype=np.float32))
        assert vec is not None
        assert np.allclose(vec, np.array([0.6, 0.8], dtype=np.float32))
