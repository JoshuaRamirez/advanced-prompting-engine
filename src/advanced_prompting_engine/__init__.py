"""Universal Prompt Creation Engine — MCP server with 12-axis philosophical manifold.

The plain Python call: ``read_lean(prompt)`` infers which of the twelve
dimensions a prompt reaches for and which it leaves out, with the words that
ground each face's score::

    from advanced_prompting_engine import read_lean
    reading = read_lean("Refactor this function and add a unit test.", mode="raw")
    reading["line"]                               # one-line inference
    reading["raw"]["faces"]["methodology"]        # weight, raw_score, confidence, grounds, ...

``read_drift(brief, writing)`` measures how far a piece of writing has drifted
from the brief it was written to, on the raw face scores. ``read_readout(prompt)``
gives a short readout: the lean with each leading face's stance on its two axes,
how focused the prompt is, its control mix, and the foundations it is missing.
"""

__version__ = "0.14.0"

__all__ = ["__version__", "read_drift", "read_lean", "read_readout"]


def __getattr__(name):
    # Lazy, so importing the package (or the MCP server) does not load the lean reader.
    if name == "read_lean":
        from advanced_prompting_engine.lean import read_lean

        return read_lean
    if name == "read_drift":
        from advanced_prompting_engine.lean.drift import read_drift

        return read_drift
    if name == "read_readout":
        from advanced_prompting_engine.lean.readout import read_readout

        return read_readout
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
