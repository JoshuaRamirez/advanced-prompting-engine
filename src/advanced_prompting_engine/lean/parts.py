"""Parts: whether a text states its purpose and its fallback, apart from its subject.

The twelve faces read what a text is about. Two things a well-formed request
does are not subjects but acts, and a text about anything can do them or leave
them out:

- ``purpose``: the text says what it is for, the end for the sake of which it
  is written (the final cause). Grammatically this is a purpose clause ("so
  that", "in order to", "so we can"), a causal clause ("because"), or a named
  end ("the goal is", "Why:").
- ``fallback``: the text says what happens if its condition is not met or its
  reader does not answer: a default, an alternative, or that no answer is
  needed. Grammatically this is a negative condition ("if not", "if no
  answer", "unless"), an alternative ("otherwise", "failing that"), a stated
  default ("by default", "my default is", "absent an answer"), a waiting
  default ("until you answer", "I will wait", "in the meantime") or the
  status quo ("stays as it is", "nothing changes").

Both are read from these markers alone, so a text's subject cannot move them:
an ask about deployment and an ask about grief that both say "otherwise I will
wait" both state a fallback. The faces' reading is not changed.

Each part lists the markers found (``marker``: which kind, ``phrase``: the
words as written, ``at``: the character offset), so a caller can see why it
was judged stated. English only.
"""

from __future__ import annotations

import re

from advanced_prompting_engine import __version__

_SUBJ = r"(?:i|we|you|they|he|she|it)"
_REPLY = r"(?:answer|reply|response|word|objection|decision|input)"

# (kind, pattern). Kinds name the grammatical form, so a caller can weigh them.
PURPOSE_MARKERS: tuple[tuple[str, str], ...] = (
    ("purpose clause", r"\bso that\b"),
    ("purpose clause", r"\bin order (?:to|that)\b"),
    ("purpose clause", r"\bso as to\b"),
    ("purpose clause", r"\bfor the sake of\b"),
    ("purpose clause", rf"\bso {_SUBJ} (?:can|could|may|might|will|would)\b"),
    ("purpose clause", r"\bwith the (?:aim|goal|purpose|intent|intention) of\b"),
    ("purpose clause", r"\b(?:meant|intended|designed|aimed) to\b"),
    ("purpose clause", r"\bso (?:that )?(?:the|this|its|my|our|your|his|her|their) [^.?!;:]{0,60}?\b(?:can|could|may|might|will|would)\b"),
    ("purpose infinitive", r"\bto (?:make sure|ensure|avoid|prevent|unblock|enable)\b"),
    ("causal clause", r"\bbecause\b"),
    ("named end", r"\b(?:the|my|our|its|this|your) (?:purpose|goal|aim|point|reason|intent|intention|objective)\b(?=\s+(?:is|was|here)\b|\s*:)"),
    ("named end", r"(?:^|\n)\s*[*_#-]*\s*(?:purpose|goal|aim|why|objective)\s*[*_]*\s*:"),
    ("named end", r"\bwhy (?:it|this) (?:came up|comes up|matters)\s*:"),
)

FALLBACK_MARKERS: tuple[tuple[str, str], ...] = (
    ("alternative", r"\botherwise\b"),
    ("alternative", r"\bor else\b"),
    ("alternative", r"\bfailing (?:that|this|which)\b"),
    ("negative condition", r"\bunless\b"),
    ("negative condition", r"\bif (?:not|no|nothing|none)\b"),
    ("negative condition", rf"\bif {_SUBJ} (?:do not|don't|does not|doesn't|cannot|can't|hear nothing)\b"),
    ("negative condition", r"\bif (?:that|this|it) fails\b"),
    ("negative condition", rf"\b(?:absent|without) (?:an?|any|your|his|her|their) {_REPLY}s?\b"),
    ("stated default", r"\bby default\b"),
    ("stated default", r"\b(?:my|our|the|your) default\b(?=\s+(?:is|will|would|stays|remains)\b|\s*:)"),
    ("stated default", r"(?:^|\n)\s*[*_#-]*\s*default\s*[*_]*\s*:"),
    ("stated default", r"\bfall ?back\b"),
    ("waiting default", r"\buntil (?:you|he|she|they|someone|then|told)\b"),
    ("waiting default", r"\b(?:in the meantime|meanwhile)\b"),
    ("waiting default", rf"\b{_SUBJ}(?:'ll| will| would| shall) (?:wait|hold|keep|leave|stay|pause)\b"),
    ("status quo", r"\b(?:stays|remains|stay|remain|is left|are left) (?:as (?:it is|they are|is)|unchanged|in place)\b"),
    ("status quo", r"\b(?:changes|touches) nothing\b|\bnothing (?:changes|happens|runs|moves)\b"),
    ("no answer needed", rf"\bno {_REPLY}s? (?:is |are )?(?:needed|required|necessary)\b"),
    ("no answer needed", r"\b(?:no action|nothing) (?:is )?(?:needed|required)\b"),
)

_PURPOSE = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in PURPOSE_MARKERS)
_FALLBACK = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in FALLBACK_MARKERS)


def _find(text: str, markers) -> list[dict]:
    found = []
    for kind, rx in markers:
        for m in rx.finditer(text):
            found.append({"marker": kind, "phrase": m.group(0).strip(" \n*_#-:"), "at": m.start()})
    found.sort(key=lambda f: f["at"])
    return found


def _part(text: str, markers) -> dict:
    found = _find(text, markers)
    return {"stated": bool(found), "markers": found}


def read_parts(text: str) -> dict:
    """Whether ``text`` states its purpose and its fallback, with the markers found.

    Returns ``purpose`` and ``fallback`` (each ``stated`` and ``markers``), a
    one-line ``line``, and the ``engine`` version. Raises ``ValueError`` on a
    text that is not a string.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    purpose = _part(text, _PURPOSE)
    fallback = _part(text, _FALLBACK)
    return {
        "engine": __version__,
        "purpose": purpose,
        "fallback": fallback,
        "line": _line(purpose, fallback),
    }


def _line(purpose: dict, fallback: dict) -> str:
    def say(name, part):
        if not part["stated"]:
            return f"{name}: not stated"
        first = part["markers"][0]
        return f'{name}: stated ("{first["phrase"]}")'

    return f"{say('purpose', purpose)}; {say('fallback', fallback)}"
