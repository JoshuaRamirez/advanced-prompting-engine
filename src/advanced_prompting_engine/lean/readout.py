"""Readout: a prompt's lean, its focus, and the foundations it is missing, from one call.

Everything here is read off one ``read_text`` reading; nothing new is scored.

- ``lean``: the leading faces, each with its stance, where it sits on its two
  axes (for example ethics toward "Consequential" and "Act"), not only how
  strongly it is attended to. A position of 0 to 3 is toward the low pole, 8 to
  11 toward the high pole, 4 and 7 slightly toward the nearer pole, 5 and 6 the
  centre.
- ``focus``: how many faces stand clearly above the others (relevance at least
  one standard deviation over the prompt's mean). One or two is focused, three
  moderate, four or more broad, none diffuse.
- ``control``: the structural, bias and mixed shares of the placed faces'
  weights, and which leads.
- ``missing``: the foundations the prompt leaves out. A face the engine could
  not place (no words for it) is ``unplaced``; a placed face whose relevance is
  at least one standard deviation under the mean is ``low``. Unplaced faces are
  reported as unplaced, never as a weight of 0.1.

Each line of the readout names the computed value it comes from.
"""

from __future__ import annotations

from advanced_prompting_engine import __version__
from advanced_prompting_engine.graph.schema import ALL_FACES, FACE_DEFINITIONS, GRID_SIZE
from advanced_prompting_engine.lean.core import Lean, read_text
from advanced_prompting_engine.math.control_type import compute_control_type_composition

# Relevance (z) at or above this is a face the prompt is focused on; at or below
# its negative, a placed face the prompt leaves low.
FOCUS_Z = 1.0

# Grid positions 0 to 11. Up to LOW_POLE_TO leans to the low pole, from
# HIGH_POLE_FROM to the high pole; the position next to the centre on either side
# leans slightly; the two centre positions are the centre. On real prompts most
# positions sit at 4 to 7, so "slightly" is the common reading, not a hedge.
LOW_POLE_TO = 3
HIGH_POLE_FROM = GRID_SIZE - 1 - LOW_POLE_TO
CENTRE = ((GRID_SIZE - 1) // 2, GRID_SIZE // 2)


def _pole(face: str, axis: str, pos: int) -> str:
    d = FACE_DEFINITIONS[face]
    low, high = d[f"{axis}_axis_low"], d[f"{axis}_axis_high"]
    if pos <= LOW_POLE_TO:
        return low
    if pos >= HIGH_POLE_FROM:
        return high
    if pos < CENTRE[0]:
        return f"slightly {low}"
    if pos > CENTRE[1]:
        return f"slightly {high}"
    return "centre"


def stance(face: str, position: dict | None) -> dict | None:
    """The face's stance on its two axes, or None when it was not placed."""
    if position is None:
        return None
    return {
        "x": {"axis": FACE_DEFINITIONS[face]["x_axis_name"], "position": position["x"],
              "toward": _pole(face, "x", position["x"])},
        "y": {"axis": FACE_DEFINITIONS[face]["y_axis_name"], "position": position["y"],
              "toward": _pole(face, "y", position["y"])},
    }


def _focus_label(n: int) -> str:
    if n == 0:
        return "diffuse"
    if n <= 2:
        return "focused"
    if n == 3:
        return "moderate"
    return "broad"


def readout_of(reading: Lean) -> dict:
    """Build the readout from a reading already made."""
    faces = reading.faces
    if not reading.leading:
        return {
            "engine": f"advanced-prompting-engine {__version__}",
            "known_words": reading.known_words,
            "thin": True,
            "lean": [],
            "focus": {"label": "none", "faces": [], "z_at_least": FOCUS_Z},
            "control": compute_control_type_composition({}),
            "missing": [],
            "line": "no reading: none of the words are known to the engine",
        }

    lean = [
        {
            "face": f,
            "weight": faces[f].weight,
            "relevance_z": faces[f].relevance_z,
            "stance": stance(f, faces[f].position),
        }
        for f in reading.leading
    ]

    focused = sorted(
        (f for f in ALL_FACES if faces[f].relevance_z >= FOCUS_Z),
        key=lambda f: faces[f].relevance_z,
        reverse=True,
    )
    focus = {"label": _focus_label(len(focused)), "faces": focused, "z_at_least": FOCUS_Z}

    placed = {f: {"weight": faces[f].weight} for f in ALL_FACES if faces[f].evidence != "unmatched"}
    control = compute_control_type_composition(placed)

    unplaced = [f for f in ALL_FACES if faces[f].evidence == "unmatched"]
    low = sorted(
        (f for f in ALL_FACES if faces[f].evidence != "unmatched" and faces[f].relevance_z <= -FOCUS_Z),
        key=lambda f: faces[f].relevance_z,
    )
    missing = [{"face": f, "why": "unplaced", "relevance_z": faces[f].relevance_z} for f in unplaced]
    missing += [{"face": f, "why": "low", "relevance_z": faces[f].relevance_z} for f in low]

    result = {
        "engine": f"advanced-prompting-engine {__version__}",
        "known_words": reading.known_words,
        "thin": reading.thin,
        "lean": lean,
        "focus": focus,
        "control": control,
        "missing": missing,
    }
    result["line"] = _line(result)
    return result


def read_readout(prompt: str) -> dict:
    """A prompt's lean (with stance), focus, control mix and missing foundations, in one call."""
    reading = read_text(prompt, "raw")
    result = readout_of(reading)
    result["reading"] = reading.to_dict()
    return result


def _line(r: dict) -> str:
    def lean_part(entry: dict) -> str:
        s = entry["stance"]
        if s is None:
            return entry["face"]
        off = [a["toward"] for a in (s["x"], s["y"]) if a["toward"] != "centre"]
        return f"{entry['face']} ({', '.join(off) if off else 'centre'})"

    parts = ["leans " + ", ".join(lean_part(e) for e in r["lean"])]
    focus = r["focus"]
    if focus["faces"]:
        parts.append(f"{focus['label']} on {', '.join(focus['faces'])}")
    else:
        parts.append("diffuse: no face stands out")
    c = r["control"]
    if c["dominant_control_type"] != "none":
        share = c[f"{c['dominant_control_type']}_share"]
        parts.append(f"{c['dominant_control_type']} control {share:.2f}")
    if r["missing"]:
        parts.append("missing " + ", ".join(f"{m['face']} ({m['why']})" for m in r["missing"]))
    else:
        parts.append("missing nothing")
    if r["thin"]:
        parts.append(f"thin: {r['known_words']} known words")
    return "; ".join(parts)
