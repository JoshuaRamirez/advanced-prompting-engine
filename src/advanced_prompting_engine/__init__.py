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
``read_trajectory(texts)`` measures a thread of texts in order (its signature,
each step's drift from the thread before it, the faces rising and falling), and
``MeasurementStore(path)`` keeps each text's measurement, without the text, so
a thread can be measured as it grows. ``create_prompt_basis(intent=...)`` is
the full construction basis (all eight stages, as the MCP tool returns it),
without starting the server.
"""

__version__ = "0.23.0"

__all__ = ["MeasurementStore", "__version__", "create_prompt_basis", "read_drift", "read_lean", "read_parts", "read_readout", "read_trajectory"]


def __getattr__(name):
    # Lazy, so importing the package (or the MCP server) does not load the lean reader.
    if name == "read_lean":
        from advanced_prompting_engine.lean import read_lean

        return read_lean
    if name == "read_drift":
        from advanced_prompting_engine.lean.drift import read_drift

        return read_drift
    if name == "read_parts":
        from advanced_prompting_engine.lean.parts import read_parts

        return read_parts
    if name == "read_readout":
        from advanced_prompting_engine.lean.readout import read_readout

        return read_readout
    if name == "create_prompt_basis":
        from advanced_prompting_engine.basis import create_prompt_basis

        return create_prompt_basis
    if name in ("read_trajectory", "MeasurementStore"):
        from advanced_prompting_engine.lean import store

        return getattr(store, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
