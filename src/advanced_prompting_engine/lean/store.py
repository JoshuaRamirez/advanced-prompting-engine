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
import os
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

    Beside the file the store keeps an index (``<file>.index.json``): how many
    bytes of the file it covers and, for each thread, the byte offset of each of
    its records. Adding a text and reading one thread use the index, so neither
    reads the whole file: only the lines added since the index was last saved
    (by another writer, say) and the thread's own lines. The index is a cache:
    if it is missing, unreadable or does not match the file, it is rebuilt from
    the file, and a store whose folder cannot be written still works without it.
    """

    INDEX_SUFFIX = ".index.json"

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.index_path = self.path.with_name(self.path.name + self.INDEX_SUFFIX)

    def add(self, text: str, thread: str = "default", at: str | None = None) -> dict:
        """Read ``text``, append its record to ``thread`` and return the record."""
        index = self._index()
        step = len(index["threads"].get(thread, []))
        rec = measure(text, thread, step, at)
        line = (json.dumps(rec, sort_keys=True) + "\n").encode("utf-8")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("ab") as fh:
            offset = os.fstat(fh.fileno()).st_size
            fh.write(line)
        if offset == index["bytes"]:
            index["threads"].setdefault(thread, []).append(offset)
            index["bytes"] = offset + len(line)
            self._save_index(index)
        return rec

    def records(self, thread: str | None = None) -> list[dict]:
        """All records, or one thread's, in the order they were added."""
        if not self.path.exists():
            return []
        if thread is not None:
            offsets = self._index()["threads"].get(thread, [])
            out = []
            with self.path.open("rb") as fh:
                for offset in offsets:
                    fh.seek(offset)
                    out.append(json.loads(fh.readline()))
            return out
        out = []
        with self.path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def threads(self) -> list[str]:
        """The threads in the store, in the order they first appear."""
        return list(self._index()["threads"])

    def trajectory(self, thread: str = "default", window: int | None = None) -> dict:
        """The trajectory of one thread."""
        result = trajectory_of(self.records(thread), window)
        result["thread"] = thread
        return result

    def _index(self) -> dict:
        """The index, brought up to date with any lines added since it was saved."""
        size = self.path.stat().st_size if self.path.exists() else 0
        index = self._load_index(size)
        if index["bytes"] < size:
            with self.path.open("rb") as fh:
                fh.seek(index["bytes"])
                pos = index["bytes"]
                for line in fh:
                    if not line.endswith(b"\n"):
                        break  # a line still being written: index it next time
                    if line.strip():
                        thread = json.loads(line).get("thread")
                        if isinstance(thread, str):
                            index["threads"].setdefault(thread, []).append(pos)
                    pos += len(line)
            if pos != index["bytes"]:
                index["bytes"] = pos
                self._save_index(index)
        return index

    def _load_index(self, size: int) -> dict:
        """The saved index if it still describes the start of the file, else an empty one."""
        empty = {"bytes": 0, "threads": {}}
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
            covered = index["bytes"]
            threads = index["threads"]
            if not isinstance(covered, int) or not isinstance(threads, dict) or not 0 <= covered <= size:
                return empty
            if covered == 0:
                return {"bytes": 0, "threads": {}}
            last = max((offs[-1], name) for name, offs in threads.items() if offs)
            with self.path.open("rb") as fh:
                fh.seek(covered - 1)
                if fh.read(1) != b"\n":
                    return empty
                fh.seek(last[0])
                if json.loads(fh.readline()).get("thread") != last[1]:
                    return empty
            return {"bytes": covered, "threads": threads}
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            return empty

    def _save_index(self, index: dict) -> None:
        """Write the index whole (a new file put in place), or leave it if the folder is read-only."""
        tmp = self.index_path.with_name(f"{self.index_path.name}.{os.getpid()}.tmp")
        try:
            tmp.write_text(json.dumps(index), encoding="utf-8")
            os.replace(tmp, self.index_path)
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass
