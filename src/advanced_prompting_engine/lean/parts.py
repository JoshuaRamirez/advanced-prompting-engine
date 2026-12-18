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
  needed. Grammatically this is a negative condition on failure or absence,
  whatever its subject ("if not", "if the server is down", "unless told
  otherwise"), an alternative ("otherwise", "failing that"), a stated
  default ("By default, ...", "my default is", "absent an answer"), a waiting
  default ("until you answer", "I will wait", "in the meantime"), the
  status quo ("stays as it is", "nothing changes"), a required failure
  behaviour ("a build that fails is refused", "any failure stops the run",
  "an error message instead of a blank chart", "even on failure") or a
  request to report what could not be done ("anything you could not test").
  An exception ("unless
  critical") and a setting's described default ("off by default") are not
  fallbacks.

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
_FAILS = (
    r"fails?|failed|breaks|is down|are down|is missing|are missing|lacks?|is wrong|are wrong|is refused|"
    r"cannot|can't|could not|couldn't|does not|doesn't|do not|don't|did not|didn't|is not|isn't|"
    r"are not|aren't|has no|have no|no longer|hear nothing|goes wrong|go wrong|went wrong|something wrong|anything wrong"
)
_STOPS = r"(?:stops?|halts?|blocks?|ends?|aborts?)"
_HANDLED = r"(?:refused|rejected|stopped|reported|blocked|held|skipped|retried|rolled back|returned|dropped|kept)"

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
    # "unless" counts when what follows is someone's word or decision ("unless told
    # otherwise", "unless he names another"), not a plain exception ("unless critical").
    ("negative condition", rf"\bunless\b(?=[^.;:?!\n]{{0,50}}?\b(?:told|otherwise|{_REPLY}s?|names|says|answers|replies|objects|decides|asks|tells|hears)\b)"),
    ("negative condition", r"\bif (?:not|no|nothing|none)\b"),
    # A condition on failure or absence, whatever its subject: "if the server is down",
    # "if the language lacks it", "if you do not hear back".
    ("negative condition", rf"\b(?:if|in case)\b[^.;:?!\n]{{1,60}}?\b(?:{_FAILS})\b"),
    ("negative condition", r"\bwhen (?:none|nothing)\b"),
    ("negative condition", rf"\b(?:absent|without) (?:an?|any|your|his|her|their) {_REPLY}s?\b"),
    # "By default, ..." opens a clause; "it is off by default" only describes a setting.
    ("stated default", r"(?:^|(?<=[.;:!?(,\n])\s*)by default\b"),
    ("stated default", r"\b(?:my|our|the|your) default\b(?=\s+(?:is|will|would|stays|remains)\b|\s*:)"),
    ("stated default", r"(?:^|\n)\s*[*_#-]*\s*default\s*[*_]*\s*:"),
    ("stated default", r"\bfall ?back\b"),
    ("waiting default", r"\buntil (?:you|he|she|they|someone|then|told)\b"),
    # "Until it is made, every run ends red": the state that holds until the act is done.
    ("waiting default", r"(?:^|(?<=[.;:!?\n])\s*)until (?:it|this|that|they|these) (?:is|are) (?:made|done|fixed|answered|decided|approved|merged|released)\b"),
    ("waiting default", r"\b(?:in the meantime|meanwhile)\b"),
    ("waiting default", rf"\b{_SUBJ}(?:'ll| will| would| shall) (?:wait|hold|keep|leave|stay|pause)\b"),
    # Something waits on the reader's word: "the merge waits for an answer", "held for your reply".
    ("waiting default", rf"\b(?:waits?|waiting|held|holds?) (?:for|on) (?:an?|your|his|her|their|the) {_REPLY}s?\b"),
    ("status quo", r"\b(?:stays|remains|stay|remain|is left|are left) (?:as (?:it is|they are|is)|unchanged|in place|on hold)\b"),
    # "Nothing changes" as a clause of its own. After a colon it labels an option's
    # effect ("no: keep it; safe: nothing changes"), and "it changes nothing" says an
    # action is harmless; neither says what happens without an answer.
    ("status quo", r"(?<!:\s)(?<!:)\bnothing (?:changes|happens|runs|moves)\b"),
    ("no answer needed", rf"\bno {_REPLY}s? (?:is |are )?(?:needed|required|necessary)\b"),
    ("no answer needed", r"\b(?:no action|nothing) (?:is )?(?:needed|required)\b"),
    # "Nothing needs you", "it needs nothing from you", "nothing for you to do".
    ("no answer needed", r"\bnothing (?:needs|requires) (?:you|him|her|them)\b|\bneeds? nothing from\b|\bnothing for (?:you|him|her|them) to do\b"),
    # What must happen when the work fails, stated as a rule rather than an if-clause:
    # "a build that fails the check is refused", "any other failure stops the run",
    # "a script that refuses is a stop", "an error message instead of a blank chart",
    # "even on failure". "the refusals stop" (failures as the subject) is not one.
    ("failure behaviour", rf"\b(?:that|which|who)\s+(?:fails?|refuses|breaks|errors?)\b[^.;:?!\n]{{0,60}}?\b(?:is|are|gets|get)\s+{_HANDLED}\b"),
    ("failure behaviour", rf"\b(?:failures?|errors?|refusals?)\s+{_STOPS}\s+(?:the|a|an|it|this|that|any|all|everything|work)\b"),
    ("failure behaviour", r"\bis a stop\b"),
    ("failure behaviour", r"\b(?:error|failure|warning)\b[^.;:?!\n]{0,40}?\binstead of\b"),
    ("failure behaviour", r"\b(?:on|upon) (?:failure|error|timeout)\b|\bin (?:the )?(?:event|case) of (?:an? )?(?:failure|error|outage|timeout)\b"),
    # Reporting what could not be done: "say anything you could not test and why".
    ("failure report", r"\b(?:anything|whatever)\s+(?:you|we|it|they|i)\s+(?:could not|couldn't|cannot|can't|did not|didn't)\b"),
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
