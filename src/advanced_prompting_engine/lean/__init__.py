"""Lean readings with just-in-time context expansion.

    from advanced_prompting_engine.lean import read_lean
    read_lean("clear unblocked work", context=["earlier: unblock the release queue"])
"""

from advanced_prompting_engine.lean.context import (
    CommandExpander,
    ContextItem,
    ContextProvider,
    ExpansionError,
    Expander,
    JsonlContextProvider,
    StaticContextProvider,
    expand_by_retrieval,
    gather_context,
)
from advanced_prompting_engine.lean.core import Lean, read_lean, read_text, shift
from advanced_prompting_engine.lean.drift import read_drift
from advanced_prompting_engine.lean.parts import read_parts
from advanced_prompting_engine.lean.readout import read_readout, readout_of
from advanced_prompting_engine.lean.store import MeasurementStore, read_trajectory, trajectory_of

__all__ = [
    "CommandExpander",
    "ContextItem",
    "ContextProvider",
    "ExpansionError",
    "Expander",
    "JsonlContextProvider",
    "Lean",
    "MeasurementStore",
    "StaticContextProvider",
    "expand_by_retrieval",
    "gather_context",
    "read_drift",
    "read_lean",
    "read_parts",
    "read_readout",
    "read_text",
    "read_trajectory",
    "readout_of",
    "shift",
    "trajectory_of",
]
