"""Universal Prompt Creation Engine — MCP server with 12-axis philosophical manifold.

The plain Python call: ``read_lean(prompt)`` infers which of the twelve
dimensions a prompt reaches for and which it leaves out, with the words that
ground each face's score::

    from advanced_prompting_engine import read_lean
    reading = read_lean("Refactor this function and add a unit test.", mode="raw")
    reading["line"]                               # one-line inference
    reading["raw"]["faces"]["methodology"]        # weight, raw_score, confidence, grounds, ...
"""

__version__ = "0.12.0"

__all__ = ["__version__", "read_lean"]


def __getattr__(name):
    # Lazy, so importing the package (or the MCP server) does not load the lean reader.
    if name == "read_lean":
        from advanced_prompting_engine.lean import read_lean

        return read_lean
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
