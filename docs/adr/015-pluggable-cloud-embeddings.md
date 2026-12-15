# ADR-015: Pluggable Cloud Vector Embeddings

## Status

Accepted

## Context

The Stage 1 Intent Parser converts natural language user intent into partial 12-dimensional grid coordinates. In v0.7.0 (ADR-013), `BAAI/bge-large-en-v1.5` was adopted as the build-time embedding source, pre-computing word and phrase projections into `semantic_bridge.npz` and `semantic_vocab.json`.

While this preserved ADR-005 (minimal runtime dependencies) and runs offline in milliseconds, it decomposes input into known vocabulary tokens and cannot compute whole-sentence embeddings for arbitrary out-of-vocabulary or multi-clause inputs.

High-dimensional cloud embedding APIs (OpenAI `text-embedding-3-large` / `text-embedding-3-small`, Google Gemini `gemini-embedding-001`) offer whole-sentence continuous semantic vectors when a caller opts in.

## Decision

Introduce a **pluggable, opt-in cloud vector embedding architecture** for Stage 1 Intent Parsing, while keeping the local BGE offline pipeline as the default.

### 1. Opt-In Configuration (Default: Local)

Configuration is controlled via environment variables:
- `APE_EMBEDDING_PROVIDER`: `"local"` (default), `"openai"`, or `"gemini"` (`"google"` alias).
- `APE_OPENAI_API_KEY` / `OPENAI_API_KEY`
- `APE_OPENAI_MODEL` (default: `"text-embedding-3-large"`), `APE_OPENAI_DIMENSIONS` (default: `3072`)
- `APE_GEMINI_API_KEY` / `GEMINI_API_KEY` / `GOOGLE_API_KEY`
- `APE_GEMINI_MODEL` (default: `"gemini-embedding-001"`), `APE_GEMINI_DIMENSIONS` (default: `2048`)
- `APE_EMBEDDING_TIMEOUT` (default: `5.0` seconds)

When unset or `"local"`, the engine executes the offline BGE `GeometricBridge` with zero network calls and zero optional dependencies.

### 2. Optional Package Extras & Lazy Imports

To keep the base package minimal (ADR-005), cloud SDKs are declared as optional extras in `pyproject.toml`:
- `pip install "advanced-prompting-engine[openai]"` (`openai>=1.0`)
- `pip install "advanced-prompting-engine[gemini]"` (`google-genai>=1.0`)

Provider SDKs are imported lazily only when that provider is selected. Choosing `"openai"` or `"gemini"` without its extra installed raises an explicit `ImportError` naming the required extra.

### 3. Provider-Calibrated Cloud Anchor Matrices

Cloud embedding spaces differ per provider, model, and dimensionality. `CloudSemanticBridge` projects normalized vectors onto 12 face centroids, 24 calibrated axis directions, and 3 phase centroids. Anchors can be loaded from pre-built `.npz` archives (by provider, model, and dimension) or calibrated directly from the active provider's embeddings of the Construct's 63 authored anchor texts and cached locally. Synthetic random anchors are never used for production builds.

### 4. Graceful Runtime Fallback

Once a cloud provider extra is installed, missing API keys, empty responses, timeouts, or network/API errors fall back cleanly to the local `GeometricBridge`.

## Related

- ADR-005 — numpy as sole runtime computational dependency (preserved for default installs)
- ADR-013 — BGE-large-en-v1.5 as build-time embedding source (retained as default local provider)
