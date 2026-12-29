"""Parts: whether a text states its purpose, its fallback and its next step, apart from its subject.

The twelve faces read what a text is about. Three things a well-formed request
or report does are not subjects but acts, and a text about anything can do them or leave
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
- ``next_step``: the text commits its writer, or the work itself, to a course
  that goes on without the reader: a first-person future ("I will confirm at
  six"), a course already under way ("the build is running now", "stage 4
  starting."), a scheduled one ("Tomorrow: deploy the fix", "it goes live with
  the next release") or a queued one ("filed as a ticket"). A step that waits
  on the reader ("if you agree, I will merge", "say yes and I will start"), one
  inside a question, a quotation or an answer option, and a refusal ("I will
  not touch it") are not next steps.

A fallback says what happens when something fails or is absent; a next step
says what happens anyway. A reader who asks "what happens if I do not answer?"
is served by either.

All are read from these markers alone, so a text's subject cannot move them:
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
    # Not "the evidence says otherwise" or "an otherwise sound plan".
    ("alternative", r"(?<!\bsays )(?<!\bsay )(?<!\bsuggests )(?<!\bshows )(?<!\ban )(?<!\bthe )\botherwise\b"),
    # "Correct this if the source says otherwise" is a condition, unlike the plain statement above.
    ("negative condition", r"\bif\b[^.;:?!\n]{1,40}?\b(?:says?|suggests|shows) otherwise\b"),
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

_VERB_AHEAD = (
    r"(?:go|run|start|begin|follow|finish|land|ship|continue|resume|return|retry|publish|deploy|close|expire|"
    r"be (?:\w+ed|sent|built|done|rerun|run|shown|taken|made))"
)
_DAY = r"(?:tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday|later today|this (?:morning|afternoon|evening))"

NEXT_STEP_MARKERS: tuple[tuple[str, str], ...] = (
    # "I will confirm at six", "we'll retry", "I am going to rerun it".
    ("commitment", r"\b(?:i|we)(?:'ll| will| shall|'m going to| am going to|'re going to| are going to)\s+(?:(?:now|then|also|next)\s+)?(?!not\b|never\b|need\b|no\b)\w+"),
    # The work's own future: "the site will go down when the tests finish".
    ("commitment", rf"\b(?!what\b|which\b|who\b|i\b|we\b|you\b)\w+ will (?:then |now |also )?{_VERB_AHEAD}\b"),
    # The present for a settled future: "I merge once the tests pass", "I keep watching".
    ("commitment", r"\b(?:i|we) (?:then |now )?(?!am\b|are\b|was\b|were\b|have\b|had\b|did\b|do\b|can\b|could\b|would\b|cannot\b|\w+ed\b)\w+(?: (?!not\b)\w+){0,4} (?:once|as soon as) (?:the|it|its|that|they|this)\b"),
    ("commitment", r"\b(?:i|we) (?:keep|continue) \w+ing\b"),
    ("under way", r"\b(?:is|are) (?:now|still|currently|already) (?:running|building|testing|working|waiting|being \w+ed)\b"),
    ("under way", r"\b(?:is|are) (?:running|building|testing)(?: now)?(?=\s*(?:[.;,)\n]|$))"),
    ("under way", r"\b(?:has|have) been (?:running|building|testing|working)\b"),
    ("under way", r"\b(?:is|are) (?:under ?way|in progress|starting)\b"),
    # "Stage 4 starting." as a clause of its own.
    ("under way", r"\bstarting(?: now)?(?=\s*(?:[.;\n]|$))"),
    ("scheduled", rf"(?:^|(?<=[.;\n])\s*)[*_-]*\s*(?:next|{_DAY})\s*[*_]*\s*:"),
    # "Next report in two hours", "Round 27 starts the count".
    ("scheduled", r"\bnext \w+ (?:in (?:about |around )?(?:\d|an?\b|one|two|three|four|five|six)|at \d|tomorrow|tonight)"),
    ("scheduled", r"\b(?:round|stage|phase|step|part|batch|wave|sprint|week|day) \d+ (?:starts|begins|follows|turns to|comes next|is next)\b"),
    ("scheduled", r"\b(?:goes|go) (?:live|out) (?:with|in|on|at|tomorrow|tonight|after|when|once)\b"),
    ("scheduled", r"\bfollows? (?:after|in|at|once|when|tomorrow|tonight|next)\b"),
    ("queued", r"\b(?:filed|queued|scheduled)\s+(?:as|for)\b|\b(?:queued|scheduled)\s+to\s+\w+"),
)
# A step that waits on the reader, or is only offered, is not a commitment.
_ON_READER = re.compile(
    r"\bif\b|\bunless\b|\b(?:once|when|after|as soon as|until|on|upon|with|without)\b[^.;:?!\n]{0,40}?\b(?:you|your)\b|"
    r"\b(?:say|reply|answer|confirm|approve|tell me|let me know)\b[^.;?!\n]{0,40}?\band (?:i|we)\b",
    re.IGNORECASE,
)
# "- yes: ...", "No, keep it ...", "later: I will do it myself": a line that offers an answer.
_OPTION_LINE = re.compile(r"\s*(?:[-*]\s+)?(?:or\s+)?[\"'*]*(?:(?:yes|no|option \w+)\s*[:,]|(?:later|wait|hold|keep)\s*:)", re.IGNORECASE)
# "No round is running", "what is running": nothing is said to go on.
_DENIED = re.compile(r"\b(?:no|none|nothing|what|which|whether|not|never)\b[^,;:]{0,40}$", re.IGNORECASE)

_PURPOSE = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in PURPOSE_MARKERS)
_FALLBACK = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in FALLBACK_MARKERS)
_NEXT_STEP = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in NEXT_STEP_MARKERS)


def _sentence(text: str, at: int) -> tuple[int, int]:
    """The bounds of the sentence (or line) that holds offset ``at``."""
    start = max(0, *(m.end() for m in re.finditer(r"[.;?!](?=\s)|\n", text[:at])), 0)
    end = re.compile(r"[.;?!](?=\s|$)|\n").search(text, at)
    return start, end.end() if end else len(text)


def _own_step(text: str, at: int) -> bool:
    """Whether the step at ``at`` is the writer's own, not offered, asked or quoted."""
    start, end = _sentence(text, at)
    sentence = text[start:end]
    if sentence.rstrip().endswith("?") or _ON_READER.search(sentence):
        return False
    line = text[text.rfind("\n", 0, at) + 1 :]
    if _OPTION_LINE.match(line):
        return False
    before = text[start:at]
    if _DENIED.search(before):
        return False
    return before.count("[") <= before.count("]") and before.count('"') % 2 == 0


def _find(text: str, markers) -> list[dict]:
    found = []
    for kind, rx in markers:
        for m in rx.finditer(text):
            found.append({"marker": kind, "phrase": m.group(0).strip(" \n*_#-:"), "at": m.start()})
    found.sort(key=lambda f: f["at"])
    return found


def _in_option_note(text: str, at: int) -> bool:
    """Whether ``at`` is in the bracketed note that follows an answer option ("keep it [... until then]").

    The bracket has words before it on its line; a line that is itself bracketed is ordinary text.
    """
    line = text[text.rfind("\n", 0, at) + 1 : at]
    opened = line.rfind("[")
    return opened > line.rfind("]") and bool(line[:opened].strip())


def _part(text: str, markers) -> dict:
    found = [m for m in _find(text, markers) if not _in_option_note(text, m["at"])]
    return {"stated": bool(found), "markers": found}


def read_parts(text: str) -> dict:
    """Whether ``text`` states its purpose, fallback and next step, with the markers found.

    Returns ``purpose``, ``fallback`` and ``next_step`` (each ``stated`` and ``markers``), a
    one-line ``line``, and the ``engine`` version. Raises ``ValueError`` on a
    text that is not a string.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    purpose = _part(text, _PURPOSE)
    fallback = _part(text, _FALLBACK)
    steps = [m for m in _find(text, _NEXT_STEP) if _own_step(text, m["at"])]
    next_step = {"stated": bool(steps), "markers": steps}
    return {
        "engine": __version__,
        "purpose": purpose,
        "fallback": fallback,
        "next_step": next_step,
        "line": _line(purpose, fallback, next_step),
    }


def _line(purpose: dict, fallback: dict, next_step: dict) -> str:
    def say(name, part):
        if not part["stated"]:
            return f"{name}: not stated"
        first = part["markers"][0]
        return f'{name}: stated ("{first["phrase"]}")'

    line = f"{say('purpose', purpose)}; {say('fallback', fallback)}"
    # Named only when stated: most texts are requests, whose writer owes no next step.
    return f"{line}; {say('next step', next_step)}" if next_step["stated"] else line
