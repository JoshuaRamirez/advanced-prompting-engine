"""Foundation-precedence flags — detect incoherent philosophical stances.

Authoritative source: Section 5, Principle 3 of
`docs/cc_genui_20260420_200730_face_importance_ranking.html`,
and CONSTRUCT-v2.md §4.3 (Complementary Pairing & Grounding).

A philosophical stance is incoherent when an evaluative face (ethics,
axiology, teleology) is strongly activated while its foundational faces
(ontology, epistemology) are near the floor, or when an applied/outward
face dominates while its theoretical grounding counterpart is near the floor.
This module surfaces those incoherent stances as explicit flags for the
skill layer to consume.

Three check kinds are computed:

  1. foundation_missing — an evaluative face is dominant but neither
     ontology nor epistemology carries enough activation to ground it.
  2. triad_cascade — within the evaluative triad (teleology grounds
     ethics grounds axiology), a downstream member dominates while an
     upstream member is at floor.
  3. grounding_missing — an applied/outward face dominates while its
     paired theoretical/inward grounding counterpart is at floor.

Thresholds intentionally mirror the prompt-refiner skill's Low/High
calibration (0.2 / 0.55) for cross-layer consistency.
"""

from __future__ import annotations

FOUNDATION_FACES: frozenset[str] = frozenset({"ontology", "epistemology"})
EVALUATIVE_FACES: frozenset[str] = frozenset({"axiology", "ethics", "teleology"})

# Internal grounding order of the evaluative triad: teleology grounds
# ethics grounds axiology (classical philosophical lineage —
# purpose precedes duty precedes worth).
EVALUATIVE_TRIAD_ORDER: list[str] = ["teleology", "ethics", "axiology"]

# Complementary theoretical-to-applied grounding pairs (CONSTRUCT-v2.md §4.3):
# (applied_outward_face, grounding_inward_face, conceptual_concern)
COMPLEMENTARY_GROUNDING_PAIRS: list[tuple[str, str, str]] = [
    ("praxeology", "ontology", "action without ontological entities"),
    ("methodology", "epistemology", "procedure without epistemic verification criteria"),
    ("heuristics", "teleology", "exploratory tactics without directional purpose"),
    ("aesthetics", "phenomenology", "formal styling without experiential awareness"),
    ("hermeneutics", "semiotics", "interpretive reading without symbolic encoding"),
]

LOW_THRESHOLD: float = 0.2
HIGH_THRESHOLD: float = 0.55


def compute_precedence_flags(coordinate: dict) -> list[dict]:
    """Flag incoherent-stance patterns.

    Args:
        coordinate: mapping of face name → dict containing "weight" in [0,1],
            or face name → float weight.

    Returns:
        List of flag dicts, each with a "type" discriminator and a
        natural-language "message" suitable for direct presentation.
        An empty list means no precedence concerns were detected.
    """
    if not coordinate:
        return []

    weights: dict[str, float] = {}
    for face, data in coordinate.items():
        if isinstance(data, dict):
            w = data.get("weight", 0.0)
        else:
            w = data
        try:
            weights[face] = float(w) if w is not None else 0.0
        except (ValueError, TypeError):
            weights[face] = 0.0

    flags: list[dict] = []

    onto_w = weights.get("ontology", 0.0)
    epis_w = weights.get("epistemology", 0.0)

    # Check 1: foundation_missing
    for eval_face in sorted(EVALUATIVE_FACES):
        ev_w = weights.get(eval_face, 0.0)
        if ev_w >= HIGH_THRESHOLD and onto_w < LOW_THRESHOLD and epis_w < LOW_THRESHOLD:
            flags.append(
                {
                    "type": "foundation_missing",
                    "face": eval_face,
                    "activation": round(ev_w, 3),
                    "foundations": {
                        "ontology": round(onto_w, 3),
                        "epistemology": round(epis_w, 3),
                    },
                    "message": (
                        f"{eval_face} dominates ({ev_w:.2f}) while both foundation "
                        f"faces are near the floor (ontology {onto_w:.2f}, "
                        f"epistemology {epis_w:.2f}). Evaluative stance without "
                        f"foundational commitments reads as incoherent."
                    ),
                }
            )

    # Check 2: triad_cascade — downstream face dominates while upstream is at floor
    # Grounding order: teleology -> ethics -> axiology
    tel_w = weights.get("teleology", 0.0)
    eth_w = weights.get("ethics", 0.0)
    axi_w = weights.get("axiology", 0.0)

    if axi_w >= HIGH_THRESHOLD and tel_w < LOW_THRESHOLD:
        flags.append(
            {
                "type": "triad_cascade",
                "dominant": "axiology",
                "missing_upstream": "teleology",
                "activations": {
                    "teleology": round(tel_w, 3),
                    "ethics": round(eth_w, 3),
                    "axiology": round(axi_w, 3),
                },
                "message": (
                    f"axiology dominates ({axi_w:.2f}) while teleology is near "
                    f"floor ({tel_w:.2f}). Worth-framing without purpose-grounding "
                    f"is classically ungrounded (teleology → ethics → axiology)."
                ),
            }
        )
    if eth_w >= HIGH_THRESHOLD and tel_w < LOW_THRESHOLD:
        flags.append(
            {
                "type": "triad_cascade",
                "dominant": "ethics",
                "missing_upstream": "teleology",
                "activations": {
                    "teleology": round(tel_w, 3),
                    "ethics": round(eth_w, 3),
                    "axiology": round(axi_w, 3),
                },
                "message": (
                    f"ethics dominates ({eth_w:.2f}) while teleology is near "
                    f"floor ({tel_w:.2f}). Duty-framing without purpose-grounding "
                    f"is classically ungrounded (teleology → ethics → axiology)."
                ),
            }
        )
    if axi_w >= HIGH_THRESHOLD and eth_w < LOW_THRESHOLD and tel_w >= LOW_THRESHOLD:
        flags.append(
            {
                "type": "triad_cascade",
                "dominant": "axiology",
                "missing_upstream": "ethics",
                "activations": {
                    "teleology": round(tel_w, 3),
                    "ethics": round(eth_w, 3),
                    "axiology": round(axi_w, 3),
                },
                "message": (
                    f"axiology dominates ({axi_w:.2f}) while ethics is near "
                    f"floor ({eth_w:.2f}). Worth without duty skips a step of "
                    f"the classical triad (teleology → ethics → axiology)."
                ),
            }
        )

    # Check 3: grounding_missing — applied face dominates while inward grounding counterpart is at floor
    for applied_face, grounding_face, concern in COMPLEMENTARY_GROUNDING_PAIRS:
        app_w = weights.get(applied_face, 0.0)
        grd_w = weights.get(grounding_face, 0.0)
        if app_w >= HIGH_THRESHOLD and grd_w < LOW_THRESHOLD:
            flags.append(
                {
                    "type": "grounding_missing",
                    "applied_face": applied_face,
                    "grounding_face": grounding_face,
                    "activation": round(app_w, 3),
                    "grounding_activation": round(grd_w, 3),
                    "message": (
                        f"{applied_face} dominates ({app_w:.2f}) while its grounding counterpart "
                        f"{grounding_face} is near floor ({grd_w:.2f}). "
                        f"{concern.capitalize()} reads as ungrounded."
                    ),
                }
            )

    return flags
