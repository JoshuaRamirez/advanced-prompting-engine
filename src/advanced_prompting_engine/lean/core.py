"""Lean: a fast, one-line reading of which dimensions a text leans on.

``create_prompt_basis`` runs all eight pipeline stages. A lean runs Stage 1
only (the intent parser) and reports, for the raw text and optionally for the
text expanded with its context:

- the leading dimensions (highest weight),
- the neglected dimensions, each marked ``least`` (lowest of the twelve: the
  weights are relative, so some face is always lowest) or ``unmatched`` (no
  evidence in the words at all),
- how many words the reading rests on, and ``thin`` when that is too few to
  trust,
- and, when both were read, the shift: which dimensions the context moved.

It loads the shipped semantic bridge once (about a third of a second) and
reads a prompt in milliseconds, with no graph, database or model.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from statistics import pstdev

from advanced_prompting_engine import __version__
from advanced_prompting_engine.graph.schema import ALL_FACES, PipelineState
from advanced_prompting_engine.lean.context import (
    MODES,
    ContextItem,
    ContextProvider,
    ExpansionError,
    Expander,
    expand_by_retrieval,
    gather_context,
)

# Fewer known words than this and the reading is marked thin.
THIN_BELOW = 8

# How many dimensions to name as leading and as neglected.
TOP_N = 3

# A shift smaller than this is noise, not a move.
SHIFT_NOISE = 0.05

_bridge = None
_parser = None


def _load():
    global _bridge, _parser
    if _parser is None:
        from advanced_prompting_engine.math.semantic import GeometricBridge
        from advanced_prompting_engine.pipeline.intent_parser import IntentParser

        bridge = GeometricBridge()
        bridge.load()
        _bridge = bridge
        _parser = IntentParser(bridge)
    return _bridge, _parser


@dataclass
class FaceReading:
    weight: float
    relevance_z: float
    evidence: str  # "intent" or "unmatched"
    # The words that pull this face up, strongest first: [{"word", "pull"}].
    # Empty when nothing in the words argues for the face.
    grounds: list[dict] = field(default_factory=list)
    # The face's relevance before the within-prompt rescale (an IDF-weighted mean
    # of discriminative similarity; can be negative). Unlike ``weight`` it is the
    # same measure in every prompt, so it is what to compare across prompts.
    raw_score: float = 0.0
    # The axis-projection confidence the weight was scaled by, in [0, 1];
    # None when the face was not placed (``evidence`` is "unmatched").
    confidence: float | None = None
    # Where the face sits on its two axes, each 0 (low pole) to 11 (high pole):
    # {"x": int, "y": int}. None when the face was not placed.
    position: dict | None = None
    # The words that pull this face's relevance down, strongest first, each
    # ``pull`` negative. Grounds and against words together sum to raw_score.
    against: list[dict] = field(default_factory=list)
    # The face's raw score for words drawn at random from the vocabulary: the
    # same in every prompt. Narrow faces (ethics) sit below zero, broad ones
    # (ontology) above, so raw scores of two faces are not on one scale.
    baseline: float = 0.0
    # raw_score - baseline: how far the words lift this face above what it
    # earns from words that say nothing about it. This is the scale on which
    # the twelve faces of one reading can be compared with each other.
    above_baseline: float = 0.0


@dataclass
class Lean:
    variant: str
    known_words: int
    thin: bool
    leading: list[str]
    neglected: list[dict]
    faces: dict[str, FaceReading] = field(default_factory=dict)
    # Neglected faces that hold the strongest single word pull of the reading:
    # one word argues hardest for the face, yet other words pull it down.
    # [{"face", "word", "pull", "raw_rank", "against", "why"}]; empty when none.
    disagreements: list[dict] = field(default_factory=list)
    line: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def read_text(text: str, variant: str = "raw") -> Lean:
    """Read the lean of one text."""
    bridge, parser = _load()
    text = (text or "").strip()
    tokens = parser._tokenize(text) if text else []
    known = bridge.known_tokens(tokens) if tokens else 0

    state = PipelineState(raw_input=text)
    parser.execute(state)
    partial = state.partial_coordinate or {f: None for f in ALL_FACES}

    disc = bridge.face_relevance(tokens) if tokens else {f: 0.0 for f in ALL_FACES}
    grounds = bridge.face_grounds(tokens) if tokens else {f: [] for f in ALL_FACES}
    against = bridge.face_against(tokens) if tokens else {f: [] for f in ALL_FACES}
    baseline = bridge.face_baseline()
    values = list(disc.values())
    mean = sum(values) / len(values)
    spread = pstdev(values) or 1.0

    faces: dict[str, FaceReading] = {}
    for face in ALL_FACES:
        entry = partial.get(face)
        if entry is None:
            faces[face] = FaceReading(
                0.1,
                round((disc[face] - mean) / spread, 2),
                "unmatched",
                grounds[face],
                round(float(disc[face]), 4),
                against=against[face],
                baseline=round(baseline[face], 4),
                above_baseline=round(float(disc[face]) - baseline[face], 4),
            )
        else:
            faces[face] = FaceReading(
                round(float(entry["weight"]), 3),
                round((disc[face] - mean) / spread, 2),
                "intent",
                grounds[face],
                round(float(disc[face]), 4),
                round(float(entry["confidence"]), 3),
                {"x": int(entry["x"]), "y": int(entry["y"])},
                against[face],
                round(baseline[face], 4),
                round(float(disc[face]) - baseline[face], 4),
            )

    order = sorted(ALL_FACES, key=lambda f: (faces[f].weight, faces[f].relevance_z), reverse=True)
    if known == 0:
        leading: list[str] = []
        neglected: list[dict] = []
    else:
        leading = order[:TOP_N]
        neglected = [
            {"face": f, "why": "unmatched" if faces[f].evidence == "unmatched" else "least"}
            for f in reversed(order[-TOP_N:])
        ]

    lean = Lean(
        variant=variant,
        known_words=known,
        thin=known < THIN_BELOW,
        leading=leading,
        neglected=neglected,
        faces=faces,
        disagreements=_disagreements(faces, neglected, disc),
    )
    lean.line = _line(lean)
    return lean


def _disagreements(faces: dict[str, FaceReading], neglected: list[dict], disc: dict[str, float]) -> list[dict]:
    """Neglected faces that hold the strongest single word pull of the reading.

    A face's weight follows its relevance, which is the sum of every word's
    pull, up and down. One word can pull a face harder than any word pulls any
    other face while the rest of the words pull it below the others; the
    reading then names the words on both sides instead of leaving the strong
    ground unexplained.
    """
    best = max(
        ((f, g) for f in ALL_FACES for g in faces[f].grounds[:1]),
        key=lambda fg: fg[1]["pull"],
        default=None,
    )
    if best is None or best[1]["pull"] <= 0:
        return []
    face, top = best
    if face not in {n["face"] for n in neglected}:
        return []
    raw_rank = 1 + sum(1 for f in ALL_FACES if disc[f] > disc[face])
    down = [a["word"] for a in faces[face].against]
    why = (
        f"'{top['word']}' pulls {face} harder than any word pulls any face, but "
        + (f"{', '.join(repr(w) for w in down)} pull it down" if down else "the other words pull it less than other faces")
        + f": its relevance ranks {raw_rank} of {len(ALL_FACES)}"
    )
    return [{"face": face, "word": top["word"], "pull": top["pull"], "raw_rank": raw_rank, "against": down, "why": why}]


def _line(lean: Lean) -> str:
    if not lean.leading:
        return "no reading: none of the words are known to the engine"
    neglect = ", ".join(
        f"{n['face']} ({'no words for it' if n['why'] == 'unmatched' else 'least'})" for n in lean.neglected
    )
    thin = f"; thin: {lean.known_words} known words" if lean.thin else ""
    return f"leans {', '.join(lean.leading)}; neglects {neglect}{thin}"


def shift(raw: Lean, expanded: Lean) -> dict:
    """Which dimensions the context moved, largest first."""
    deltas = {f: round(expanded.faces[f].weight - raw.faces[f].weight, 3) for f in ALL_FACES}
    moved = sorted(((f, d) for f, d in deltas.items() if abs(d) >= SHIFT_NOISE), key=lambda p: abs(p[1]), reverse=True)
    if not moved:
        line = "context moved nothing"
    else:
        line = "context moved " + ", ".join(f"{f} {'+' if d > 0 else ''}{d:.2f}" for f, d in moved[:4])
    leading_changed = raw.leading != expanded.leading
    return {"faces": deltas, "largest": [list(p) for p in moved[:4]], "leading_changed": leading_changed, "line": line}


def read_lean(
    prompt: str,
    context: list[ContextItem | dict | str] | None = None,
    mode: str = "retrieval",
    providers: list[ContextProvider] | None = None,
    hints: dict | None = None,
    expander: Expander | None = None,
    max_context_chars: int | None = None,
) -> dict:
    """Read a prompt's lean raw and, when there is context, expanded.

    ``mode`` is ``raw`` (no expansion), ``retrieval`` (the prompt followed by the
    retrieved context) or ``model`` (an Expander rewrites prompt plus context;
    if it fails, the reading falls back to retrieval and says so).
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")

    raw = read_text(prompt, "raw")
    result: dict = {
        "engine": f"advanced-prompting-engine {__version__}",
        "mode": mode,
        "raw": raw.to_dict(),
        "expanded": None,
        "shift": None,
        "context_items": 0,
        "notes": [],
    }

    if mode == "raw":
        result["line"] = raw.line
        return result

    items = gather_context(prompt, context, providers, hints)
    result["context_items"] = len(items)
    result["context_sources"] = sorted({i.source for i in items})

    expanded_text = None
    used_mode = mode
    if mode == "model":
        if expander is None:
            result["notes"].append("model mode without an expander: read by retrieval instead")
            used_mode = "retrieval"
        else:
            try:
                expanded_text = expander.expand(prompt, items)
            except ExpansionError as exc:
                result["notes"].append(f"model expansion failed ({exc}): read by retrieval instead")
                used_mode = "retrieval"
    if expanded_text is None:
        if not items:
            result["notes"].append("no context found: raw reading only")
            result["line"] = raw.line
            return result
        kwargs = {} if max_context_chars is None else {"max_chars": max_context_chars}
        expanded_text = expand_by_retrieval(prompt, items, **kwargs)

    expanded = read_text(expanded_text, used_mode)
    moved = shift(raw, expanded)
    result["mode"] = used_mode
    result["expanded"] = expanded.to_dict()
    result["shift"] = moved
    result["line"] = f"raw: {raw.line} | with context ({used_mode}): {expanded.line} | {moved['line']}"
    return result
