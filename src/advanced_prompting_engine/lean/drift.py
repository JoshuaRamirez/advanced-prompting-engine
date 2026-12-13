"""Drift: how far a piece of writing has moved from the brief it was written to.

Both texts are read with ``read_text`` and compared on their raw face scores
(relevance before the within-prompt rescale), which are the same measure in
every text. The rescaled weights rank faces inside one text only, so they are
not compared here.

- ``fit`` is the correlation of the two twelve-face profiles, each centred on
  its own mean: 1 when the writing reaches for the dimensions in the same
  proportions as the brief, 0 when unrelated, below 0 when it reaches for the
  ones the brief left out.
- ``drift`` is ``(1 - fit) / 2``, in [0, 1]: 0 is no drift, 0.5 unrelated.
- ``dropped`` names the brief's leading dimensions that the writing ranks in its
  lower half; ``added`` names the writing's leading dimensions that the brief
  ranks in its lower half.

On his own prompts, a prompt and the next one in the same conversation drift
about 0.15 on average and two prompts from different conversations about 0.24.
"""

from __future__ import annotations

from math import sqrt

from advanced_prompting_engine import __version__
from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean.core import TOP_N, Lean, read_text

# The lower half of the twelve faces, by rank.
LOWER_HALF_FROM = len(ALL_FACES) // 2


def _ranked(lean: Lean) -> list[str]:
    return sorted(ALL_FACES, key=lambda f: lean.faces[f].raw_score, reverse=True)


def _fit(a: list[float], b: list[float]) -> float | None:
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    xa, xb = [v - ma for v in a], [v - mb for v in b]
    na, nb = sqrt(sum(v * v for v in xa)), sqrt(sum(v * v for v in xb))
    if na == 0 or nb == 0:
        return None
    return sum(x * y for x, y in zip(xa, xb)) / (na * nb)


def read_drift(brief: str, writing: str) -> dict:
    """Measure how far ``writing`` has drifted from ``brief``.

    Returns ``fit``, ``drift``, the ``dropped`` and ``added`` dimensions, each
    face's raw score in both texts, a one-line reading, and both leans. When
    either text has no known words, ``fit`` and ``drift`` are None.
    """
    b = read_text(brief, "brief")
    w = read_text(writing, "writing")
    b_rank, w_rank = _ranked(b), _ranked(w)

    faces = {
        f: {
            "brief": b.faces[f].raw_score,
            "writing": w.faces[f].raw_score,
            "delta": round(w.faces[f].raw_score - b.faces[f].raw_score, 4),
            "brief_rank": b_rank.index(f) + 1,
            "writing_rank": w_rank.index(f) + 1,
        }
        for f in ALL_FACES
    }

    fit = None
    if b.known_words and w.known_words:
        fit = _fit([b.faces[f].raw_score for f in ALL_FACES], [w.faces[f].raw_score for f in ALL_FACES])

    if fit is None:
        dropped: list[str] = []
        added: list[str] = []
        drift = None
    else:
        fit = round(fit, 3)
        drift = round((1 - fit) / 2, 3)
        dropped = [f for f in b_rank[:TOP_N] if w_rank.index(f) >= LOWER_HALF_FROM]
        added = [f for f in w_rank[:TOP_N] if b_rank.index(f) >= LOWER_HALF_FROM]

    thin = b.thin or w.thin
    return {
        "engine": f"advanced-prompting-engine {__version__}",
        "fit": fit,
        "drift": drift,
        "dropped": dropped,
        "added": added,
        "thin": thin,
        "faces": faces,
        "line": _line(fit, drift, dropped, added, b, w),
        "brief": b.to_dict(),
        "writing": w.to_dict(),
    }


def _line(fit, drift, dropped, added, b: Lean, w: Lean) -> str:
    if fit is None:
        which = "the brief" if not b.known_words else "the writing"
        return f"no reading: none of the words in {which} are known to the engine"
    parts = [f"drift {drift:.2f} from the brief (fit {fit:+.2f})"]
    parts.append("dropped " + ", ".join(dropped) if dropped else "dropped nothing the brief leads with")
    if added:
        parts.append("added " + ", ".join(added))
    if b.thin or w.thin:
        thin = [n for n, lean in (("brief", b), ("writing", w)) if lean.thin]
        parts.append(f"thin: {' and '.join(thin)} has few known words")
    return "; ".join(parts)
