#!/usr/bin/env python3
"""Build cloud anchor artifacts for OpenAI and Gemini embedding models.

Authoritative source: ADR-015 (Pluggable Cloud Vector Embeddings).

Queries a live embedding provider (when configured via environment variables)
and saves calibrated anchor matrices. Live builds fail loudly rather than
overwriting production artifacts with synthetic vectors; synthetic test anchors
are generated only when ``--synthetic`` and ``--output-dir`` are both passed.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.math.cloud_bridge import (
    PHASE_NAMES,
    CloudSemanticBridge,
    anchor_filename,
)
from advanced_prompting_engine.providers.config import EmbeddingConfig
from advanced_prompting_engine.providers.factory import get_embedding_provider


def generate_synthetic_anchors(dimensions: int, seed: int = 42) -> CloudSemanticBridge:
    """Generate deterministic orthogonal pseudo-embeddings for offline tests only."""
    rng = np.random.RandomState(seed)

    raw_face = rng.randn(len(ALL_FACES), dimensions).astype(np.float32)
    face_centroids = raw_face / np.linalg.norm(raw_face, axis=1, keepdims=True)

    raw_axis = rng.randn(len(ALL_FACES) * 2, dimensions).astype(np.float32)
    axis_directions = raw_axis / np.linalg.norm(raw_axis, axis=1, keepdims=True)

    cal_low = np.full(len(ALL_FACES) * 2, -0.35, dtype=np.float32)
    cal_high = np.full(len(ALL_FACES) * 2, 0.35, dtype=np.float32)

    raw_phase = rng.randn(len(PHASE_NAMES), dimensions).astype(np.float32)
    phase_centroids = raw_phase / np.linalg.norm(raw_phase, axis=1, keepdims=True)

    return CloudSemanticBridge.from_arrays(
        face_centroids=face_centroids,
        axis_directions=axis_directions,
        cal_low=cal_low,
        cal_high=cal_high,
        phase_centroids=phase_centroids,
        provider="synthetic",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build cloud anchor artifacts for APE.")
    parser.add_argument(
        "--provider",
        choices=["openai", "gemini"],
        default=None,
        help="Cloud provider to build anchors for (defaults to APE_EMBEDDING_PROVIDER).",
    )
    parser.add_argument(
        "--dimensions",
        type=int,
        default=None,
        help="Embedding vector dimensionality.",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Generate synthetic test anchors instead of calling a live API (requires --output-dir).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory where anchor .npz files will be written.",
    )
    args = parser.parse_args(argv)

    if args.synthetic:
        if args.output_dir is None:
            print(
                "Refusing to write synthetic anchors to package data without --output-dir.",
                file=sys.stderr,
            )
            return 2
        provider_name = args.provider or "openai"
        dims = args.dimensions or (3072 if provider_name == "openai" else 2048)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        out_path = args.output_dir / anchor_filename(provider_name, dims)
        bridge = generate_synthetic_anchors(dims)
        bridge.save(out_path)
        print(f"Saved synthetic test anchors to {out_path}")
        return 0

    if args.provider:
        os.environ["APE_EMBEDDING_PROVIDER"] = args.provider
    if args.dimensions:
        if args.provider == "gemini":
            os.environ["APE_GEMINI_DIMENSIONS"] = str(args.dimensions)
        elif args.provider == "openai":
            os.environ["APE_OPENAI_DIMENSIONS"] = str(args.dimensions)

    config = EmbeddingConfig.from_env()
    if config.provider == "local":
        print(
            "Select --provider openai|gemini or set APE_EMBEDDING_PROVIDER to build live anchors.",
            file=sys.stderr,
        )
        return 2

    provider = get_embedding_provider(config)
    if provider.provider_name == "local" or not provider.is_available():
        print(
            f"Missing API key for provider {config.provider!r}; aborting without modifying artifacts.",
            file=sys.stderr,
        )
        return 1

    bridge = CloudSemanticBridge()
    if not bridge.build_from_provider(provider):
        print(
            f"Live anchor calibration failed for {provider.provider_name}; existing artifacts preserved.",
            file=sys.stderr,
        )
        return 1

    out_dir = args.output_dir or (PROJECT_ROOT / "src" / "advanced_prompting_engine" / "data")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / anchor_filename(
        provider.provider_name,
        bridge.dimensions,
        model=provider.model_name,
    )
    bridge.save(out_path)
    print(f"Saved live anchors to {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
