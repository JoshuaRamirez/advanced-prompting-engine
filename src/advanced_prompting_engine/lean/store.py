"""A small store of each text's measurement, and the trajectory of a thread of texts.

Each text is read once (``read_text``) and kept as a record of its raw face
scores and per-face confidences: never the text itself, only its sha256 and
length. Records are grouped by ``thread`` (a conversation, a document's
drafts, a run of prompts to one model) and kept in order.

From a thread's records:

- ``signature`` is the mean raw score of each face over the thread's readable
  (not thin) texts: what the thread as a whole reaches for. On real prompt
  conversations, a conversation's running signature tells its next prompt
  from another conversation's a little better than the previous prompt alone.
- each step's ``drift_from_previous`` and ``drift_from_signature`` (the
  signature of the steps before it, or of the last ``window`` of them) use the
  same measure as ``read_drift``: ``(1 - fit) / 2`` on the raw scores.
- ``trend`` is each face's least-squares slope of raw score per step;
  ``rising`` and ``falling`` name the faces moving most, once there are at
  least ``MIN_TREND_STEPS`` readable steps.

``read_trajectory(texts)`` does this for a list of texts without a store.
``MeasurementStore(path)`` keeps records in a JSON Lines file, so a thread can
be measured as it grows.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from advanced_prompting_engine import __version__
from advanced_prompting_engine.graph.schema import ALL_FACES
from advanced_prompting_engine.lean.core import TOP_N, read_text
from advanced_prompting_engine.lean.drift import _fit

# Fewer readable steps than this and no face is called rising or falling.
MIN_TREND_STEPS = 3


def measure(text: str, thread: str = "default", step: int = 0, at: str | None = None) -> dict:
    """Read one text and return its measurement record (without the text)."""
    lean = read_text(text, "raw")
    body = (text or "").encode("utf-8")
    return {
        "thread": thread,
        "step": step,
        "at": at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(body).hexdigest(),
        "chars": len(text or ""),
        "engine": f"advanced-prompting-engine {__version__}",
        "known_words": lean.known_words,
        "thin": lean.thin,
        "raw": {f: lean.faces[f].raw_score for f in ALL_FACES},
        "confidence": {f: lean.faces[f].confidence for f in ALL_FACES},
    }


def _drift(a: dict, b: dict) -> float | None:
    fit = _fit([a[f] for f in ALL_FACES], [b[f] for f in ALL_FACES])
    return None if fit is None else round((1 - fit) / 2, 3)


def _mean(profiles: list[dict]) -> dict:
    return {f: sum(p[f] for p in profiles) / len(profiles) for f in ALL_FACES}


def _leading(profile: dict) -> list[str]:
    return sorted(ALL_FACES, key=lambda f: profile[f], reverse=True)[:TOP_N]


def _slope(ys: list[float]) -> float:
    n = len(ys)
    mx = (n - 1) / 2
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in range(n))
    return sum((x - mx) * (y - my) for x, y in enumerate(ys)) / den if den else 0.0


def trajectory_of(records: list[dict], window: int | None = None) -> dict:
    """The trajectory of a thread from its records, in the order given.

    ``window`` limits each step's signature to the last ``window`` readable
    steps before it (None: all of them). Thin records are listed but take no
    part in the signature, the drifts or the trend.
    """
    if window is not None and window < 1:
        raise ValueError("window must be at least 1")
    steps = []
    seen: list[dict] = []
    for i, rec in enumerate(records):
        step = {"step": i, "sha256": rec.get("sha256"), "thin": rec["thin"], "leading": _leading(rec["raw"])}
        if rec["thin"]:
            step.update(drift_from_previous=None, drift_from_signature=None)
        else:
            prior = seen[-window:] if window else seen
            step["drift_from_previous"] = _drift(seen[-1], rec["raw"]) if seen else None
            step["drift_from_signature"] = _drift(_mean(prior), rec["raw"]) if prior else None
            seen.append(rec["raw"])
        steps.append(step)

    readable = len(seen)
    signature = _mean(seen) if seen else None
    trend = {f: round(_slope([p[f] for p in seen]), 6) for f in ALL_FACES} if readable >= 2 else None
    rising: list[str] = []
    falling: list[str] = []
    if trend and readable >= MIN_TREND_STEPS:
        order = sorted(ALL_FACES, key=lambda f: trend[f], reverse=True)
        rising = [f for f in order[:TOP_N] if trend[f] > 0]
        falling = [f for f in reversed(order[-TOP_N:]) if trend[f] < 0]

    return {
        "engine": f"advanced-prompting-engine {__version__}",
        "steps": steps,
        "readable": readable,
        "window": window,
        "signature": {f: round(v, 6) for f, v in signature.items()} if signature else None,
        "signature_leading": _leading(signature) if signature else [],
        "trend": trend,
        "rising": rising,
        "falling": falling,
        "line": _line(len(records), readable, signature, rising, falling, steps),
    }


def _line(total, readable, signature, rising, falling, steps) -> str:
    if not readable:
        return f"no reading: none of the {total} texts has enough known words"
    parts = [f"{readable} of {total} texts read; the thread leans {', '.join(_leading(signature))}"]
    if rising:
        parts.append("rising " + ", ".join(rising))
    if falling:
        parts.append("falling " + ", ".join(falling))
    last = next((s for s in reversed(steps) if s["drift_from_signature"] is not None), None)
    if last is not None:
        parts.append(f"last text drifts {last['drift_from_signature']:.2f} from the thread before it")
    return "; ".join(parts)


def read_trajectory(texts: list[str], window: int | None = None) -> dict:
    """Read a list of texts in order (one thread) and return its trajectory."""
    if isinstance(texts, str) or not isinstance(texts, list):
        raise TypeError("texts must be a list of strings")
    return trajectory_of([measure(t, "thread", i) for i, t in enumerate(texts)], window)


class MeasurementStore:
    """Measurement records in a JSON Lines file, one line per text, grouped by thread.

    The text itself is never written: only its sha256, length and face scores.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def add(self, text: str, thread: str = "default", at: str | None = None) -> dict:
        """Read ``text``, append its record to ``thread`` and return the record."""
        step = len(self.records(thread))
        rec = measure(text, thread, step, at)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec

    def records(self, thread: str | None = None) -> list[dict]:
        """All records, or one thread's, in the order they were added."""
        if not self.path.exists():
            return []
        out = []
        with self.path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if thread is None or rec.get("thread") == thread:
                    out.append(rec)
        return out

    def threads(self) -> list[str]:
        """The threads in the store, in the order they first appear."""
        return list(dict.fromkeys(r["thread"] for r in self.records()))

    def trajectory(self, thread: str = "default", window: int | None = None) -> dict:
        """The trajectory of one thread."""
        result = trajectory_of(self.records(thread), window)
        result["thread"] = thread
        return result
