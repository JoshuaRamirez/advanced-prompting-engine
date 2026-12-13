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

__all__ = [
    "CommandExpander",
    "ContextItem",
    "ContextProvider",
    "ExpansionError",
    "Expander",
    "JsonlContextProvider",
    "Lean",
    "StaticContextProvider",
    "expand_by_retrieval",
    "gather_context",
    "read_drift",
    "read_lean",
    "read_text",
    "shift",
]
