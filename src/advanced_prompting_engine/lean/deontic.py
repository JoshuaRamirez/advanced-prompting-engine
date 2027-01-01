"""Permission and release: what a text leaves its reader free to do, and what it frees the reader from.

The two acts are read by their deontic form, not by a list of whole phrases. In deontic
logic a permission is a possibility granted to someone (``may p``) and a release is an
obligation denied (``not (must p)``); a prohibition (``must not p``) is neither. The same words
carry all three, and also ability ("you can speak French"), questions ("can you ...?") and
statements about other people ("staff may leave at five"). So each clause is read for four
things in turn:

- mood: a question grants nothing, but a parenthesis or an earlier clause beside one can;
- whose freedom it is: the reader ("you", an order without a subject, or the piece asked for),
  in the main clause, not in a subordinate one ("so you can ...", "what you may ...");
- the operator: possibility (can, may, free to, fine, up to you) or necessity (have to, need,
  required, matter, worry);
- negation, and what it applies to: a denied necessity is a release, a denied possibility a
  prohibition.

English only.
"""

from __future__ import annotations

import re

_I = re.IGNORECASE

# What may stand before the subject of a main clause: "and then", "well,", "also".
_LEAD = (
    r"^[\s\"'“‘*_>#-]*(?:(?:and|but|so|then|also|or|well|ok|okay|oh|ah+|no|yes|yeah|sure|actually|maybe|perhaps|now|again|please|thanks|"
    r"thank you|sorry|first|otherwise|alternatively|though|btw|of course|in that case|if not|for now|this time|plus|instead)\b[\s,:.!]*)*"
)
_ADV = r"(?:(?:also|just|always|then|even|now|certainly|of course|definitely|totally|still|instead|simply|really|probably|obviously|either|optionally|freely)\s+)*"
_NOT = r"(?:not|n['’]?t)"
_LEAVE = r"(?:ok|okay|fine|alright|all right|acceptable|permitted|allowed|permissible|welcome|optional|no problem)"
# "You can see", "you can do it": what someone is able to do, or how things look.
_ABILITY = r"(?:see|hear|imagine|understand|speak|guess (?:how|what|why)|tell (?:that|from|by|if)|find|buy|get|learn|access|help|count on|trust|do (?:it|this|that|better|so)\b|currently|only|not|n['’]?t|never|no longer|hardly)"
_PIECE = r"(?:it|this|that|they|these|those|there|(?:the|your|each|every) (?:[\w'-]+ ){1,3}?)"
# The orders that most often carry "if needed"; a list of things ("gloves if needed") is no order.
_DO = (
    r"(?:use|add|include|make|make up|invent|guess|speculate|assume|ask|change|adjust|expand|shorten|skip|omit|leave|split|combine|improvise|estimate|"
    r"write|give|provide|explain|search|look up|correct|edit|rewrite|replace|remove|repeat|continue|try|put|keep|take|cite|quote|create|draw|round)"
)
_WISH = r"(?:like|want|wish|prefer|please|choose|feel like|see fit|think (?:is )?(?:best|fits?|right))"

_PERMISSION: tuple[tuple[str, str], ...] = (
    # A possibility granted to the reader, in the main clause.
    ("may", r"(?!\W*so\b)" + _LEAD + rf"you(?:['’]re| are)?\s+{_ADV}(?:can|may(?! (?:be|have|need|want|find|notice|think|know|wonder|recall|remember)\b)|free to|allowed to|welcome to|permitted to)\s+{_ADV}(?!{_ABILITY}\b)\w+"),
    ("may", r"^\W*if (?!you (?:want|need|wish|would like|['’]d like) to\b)[^,]{3,80}, (?:then )?you\s+" + _ADV + rf"(?:can|may(?! (?:be|have|need|want|find|notice|think|know|wonder|recall|remember)\b))\s+{_ADV}(?!{_ABILITY}\b)\w+"),
    ("may", r"\byou (?:have|['’]ve got|have got) (?:my |full |complete )?(?:permission|leave|freedom|free rein)\b"),
    ("invitation", r"\b(?:feel|be) free\b(?! (?:from|of)\b)|\bbe my guest\b|\bhelp yourself\b|\b(?:do not|don['’]?t) (?:hesitate|be afraid|be shy)\b"),
    ("invitation", r"(?!.*\bplease\b)" + _LEAD + r"(?:you (?:can|may) )?(?:go (?:right )?ahead|go for it)\b(?! and\b)"),
    # The same possibility granted of an act or a thing: "it is fine to guess", "any order is fine".
    ("impersonal leave", _LEAD + rf"(?:(?:it|this|that)(?:['’]s| is| would be| will be) )?(?:also |perfectly |totally |completely |absolutely |quite )?{_LEAVE} (?:to|if|for you to|with me (?:to|if))\b(?! (?:you|it|they) (?:can|do|does|is|are)\s*(?:not|n?['’]?t)\b)"),
    ("impersonal leave", _LEAD + rf"(?!(?:i|we|he|she|it|this|that|everything|all|none|no|nothing|what|who|which|how|why|when|where|if|is|are)\b)(?![^.]*\b(?:your|answer|first|second|last)\b)(?:[\w'’-]+ ){{1,8}}?(?:is|are|would be|will be) (?:also |perfectly |totally |completely |just )?{_LEAVE}(?=\s*(?:$|[.,;:!)]|too\b|as well\b|here\b|with me\b|by me\b))"),
    ("impersonal leave", _LEAD + r"(?:an?|any|anything|just) (?:[\w'’-]+ ){0,6}?(?:will do|would do|works|will work|would work|goes)\b(?=\s*(?:$|[.,;:!)]|too\b|as well\b|for me\b))"),
    # The choice is handed over.
    ("free choice", r"\b(?:is|['’]s|are|leave (?:it|that|this|[\w ]{1,30})) (?:entirely |all |completely |totally )?up to you\b|^\W*up to you\b"),
    ("free choice", r"\b(?:your (?:choice|call|pick|discretion)|of your (?:own )?(?:choice|choosing)|you (?:decide|choose|pick))\b(?=\s*(?:$|[.,;:!)]))"),
    ("free choice", rf"\b(?:however|whatever|whichever|wherever|whenever|as (?:many|much|long|few)(?: [\w-]+){{0,3}} as|any(?: [\w-]+){{1,4}}|anything|any way|anyone)\s+(?:that )?you(?:['’]d)? {_WISH}\b"),
    ("free choice", _LEAD + r"(?:you|i(?:['’]ll| will)? let you) (?:get to |can )?(?:pick|choose|decide)\b(?! (?:to|not)\b)"),
    ("free choice", r"\b(?:i|we) (?:have no|do not have an?y?|don['’]?t have an?y?|dont have an?y?) (?:particular |specific |strong |real )?preferences?\b|\bno preferences?\b"),
    ("free choice", r"\b(?:nothing|no one thing|no [a-z]+) in particular\b"),
    ("free choice", rf"\bas you {_WISH}\b"),
    ("free choice", _LEAD + r"(?:just )?(?:pick|choose|use|take|select|invent|write|give me|tell me|make up) (?:any|anything|whatever|whichever)\b"),
    ("free choice", r"\b(?:i|we) (?:do not|don['’]?t|dont) (?:really )?(?:care|mind)\b(?! (?:about|for)\b)"),
    # An act left to the reader's judgement: "use pseudocode if necessary". Not "if you want to comply, ...".
    ("left open", _LEAD + rf"{_DO}\b.*? (?:if|when|where) (?:necessary|needed|need be|appropriate|you (?:like|want|wish|prefer|must|have to|need to|need))\b(?=\s*(?:$|[.,;:!)]))"),
    ("left open", r"^\W*if you (?:like|want|wish|prefer)\s*,"),
)

_RELEASE: tuple[tuple[str, str], ...] = (
    # A necessity denied of the reader or of the piece. "You don't have to be so rude" is a reproach.
    ("no duty", rf"(?:{_LEAD}|, |\b(?:that|to me|i (?:think|guess|mean)) )(?:you|we|{_PIECE})\s*{_ADV}(?:do|does|did|need|is|are|will|would|has|have)\s*{_NOT}\s+(?:really |actually |even |necessarily )?(?:have to|need(?:ed)?|necessary|required?|obliged|necessarily|got to|matter|important)\b(?! (?:to )?(?:be|sound|act|get) (?:so|that|such|this)\b)"),
    ("no duty", _LEAD + rf"you need(?:n['’]?t| not)\b|{_LEAD}you (?:are|['’]re) (?:under )?no(?:t| longer)? (?:obligation|obliged|required|expected)\b"),
    ("no duty", _LEAD + r"(?:there(?:['’]s| is| was| will be) |you have |i see |with )?(?:really )?(?:no|not any|zero) (?:need|obligation|requirement|rush|hurry|pressure)\b"),
    ("no duty", _LEAD + r"(?:it(?:['’]s| is) )?(?:not|no longer) (?:really |strictly )?(?:necessary|needed|required|important|relevant)\b"),
    ("no duty", _LEAD + r"(?!(?:i|we|he|she|why|how|what|if|who)\b)(?:[\w'’-]+ ){1,4}(?:does|do|is|are)\s*(?:not|n['’]?t) (?:really )?(?:matter|important|relevant|necessary|required)\b(?=\s*(?:$|[.,;:!)]|here\b|to me\b|for (?:me|this|now)\b))"),
    ("no duty", r"\b(?:ok|okay|fine|alright|all right|no problem) if (?:you|it|there|they) (?:can|do|does|is|are|could|have)\s*(?:not|n?['’]?t|no)\b|\b(?:ok|okay|fine|alright|all right|no problem) (?:not to|if not)\b"),
    ("no duty", _LEAD + r"(?:do not|does not|doesn['’]?t|don['’]?t|no) matter\b(?! (?:what|how|who|if|where|when)\b)"),
    # A worry lifted.
    ("worry lifted", _LEAD + rf"(?:you )?(?:(?:do|need) ?{_NOT}|dont|no need to) (?:you )?(?:have to |need to )?(?:even )?(?:worry|bother|sweat|stress|fret|mind|feel (?:obliged|pressured|bad|sorry))\b"),
    ("worry lifted", _LEAD + r"no (?:worries|bother|apolog(?:y|ies) (?:needed|necessary|required))\b"),
    # An earlier request or expectation taken back.
    ("withdrawn", r"\bnever ?mind\b(?! the\b.*\?)"),
    ("withdrawn", _LEAD + r"(?:you (?:can|may|could) |let['’]?s |just |please )*(?:forget|disregard|scrap|ignore|cancel|drop)\s+(?:about\s+)?(?:it|this|that|everything|(?:my|the|what|all|those|these)\b[^.]*?\b(?:last|previous|earlier|above|first|second|third|question|questions|request|instructions?|message|prompt|part|said|asked|before|idea))\b"),
    ("withdrawn", _LEAD + r"(?:you (?:can|may|could) |let['’]?s |just |please )*(?:leave|skip|ignore|forget|drop|stop)\b[^.?!]{1,50}\b(?:for now|for later|for the moment|for today|this time)\b"),
    ("withdrawn", _LEAD + rf"you\s+{_ADV}(?:can|may)\s+{_ADV}(?:stop|skip|omit|ignore|leave out|drop|forget|disregard|relax|rest)\b"),
    ("withdrawn", r"\bi (?:no longer (?:need|want|require)|(?:do not|don['’]?t|dont) (?:need|want)\b[^.?!,]{0,40}\b(?:any ?more|any longer|after all|now))\b"),
    ("withdrawn", r"\bi(?:['’]ve| have)? (?:given up|gave up) on\b(?! me\b)"),
    # Nothing further is asked.
    ("enough", _LEAD + r"(?:i think |i guess |i believe )?(?:that|this|it)(?:['’]s|['’]ll be| is| was| will be| should be| would be) (?:all|enough|it|everything)\b(?=\s*(?:$|[.,;:!)]|for (?:now|today|me|the moment)\b|thanks\b|thank\b|(?:the [\w]+ )?(?:that )?i (?:need|needed|want|wanted)\b|from me\b))"),
    ("enough", _LEAD + r"(?:i (?:do not|don['’]?t) (?:need|want|have) anything|(?:i (?:have |need |want )|there is )?nothing) (?:else|more|further)\b(?: (?:is )?(?:needed|required|for now|questions|thanks|thank you|to (?:ask|add|say)))?(?=\s*(?:$|[.,;:!)]))"),
    ("enough", r"\b(?:i |we )?(?:(?:really |currently )?(?:do not|don['’]?t|dont) (?:really )?have any|have no|no) (?:more|other|further|additional) (?:questions?|requests?|needs?)\b"),
)

_PERMISSION_RX = tuple((k, re.compile(p, _I)) for k, p in _PERMISSION)
_RELEASE_RX = tuple((k, re.compile(p, _I)) for k, p in _RELEASE)

_SENTENCE = re.compile(r"[^.?!\n]+(?:\.(?=\S)[^.?!\n]*)*[.?!]*")
# A new clause: a parenthesis, or a comma or conjunction before a fresh subject, verb or condition.
_BREAK = re.compile(
    r"[()\[\]:;]|\s[-–—]\s|,\s*(?=(?:and |but |so |or |then )?(?:you|it|this|that|i|we|can|could|would|will|please|feel|go|no|do|don|just|any|there|never|if|what|how|why|where)\b)"
    r"|\s(?=(?:and|but|so|or|then|because|although|though) (?:also |then |please |just )*(?:you|it|this|that['’]?s?|feel|no|there|do not|don['’]?t|never|any)\b)",
    _I,
)
# A run of text this long without a break is no clause; what follows is not read, which bounds the cost.
_LONGEST = 600
_ASKS = re.compile(r"^\W*(?:(?:and|but|so|or|then|also|ok|okay|well)\W+)*(?:what|which|who|whom|whose|when|where|why|how|at what|in what|can|could|may|might|do|does|did|is|are|am|was|were|will|would|should|shall|have|has)\b(?! not\b|n['’]?t (?:worry|bother|mind))", _I)
_CONDITION = re.compile(r"^\W*(?:if|unless|when|because|since|so that|whether)\b[^,]*$", _I)


def _clauses(text: str):
    """Each clause that is not a question, with its offset."""
    for s in _SENTENCE.finditer(text):
        sentence, asked = s.group(0), s.group(0).rstrip(" \"'”’)*_").endswith("?")
        cuts = [0]
        for b in _BREAK.finditer(sentence):
            # "If you want, ..." keeps its comma and what follows, so that the condition is read with its result.
            if sentence[b.start()] == "," and _CONDITION.match(sentence[cuts[-1] : b.start()]):
                continue
            cuts.append(b.end())
        cuts.append(len(sentence))
        spans = [(a, b) for a, b in zip(cuts, cuts[1:]) if re.search(r"\w", sentence[a:b])]
        for i, (a, b) in enumerate(spans):
            clause = sentence[a : min(b, a + _LONGEST)]
            bracketed = sentence[:a].rstrip().endswith("(")
            if asked and not bracketed and (i == len(spans) - 1 or _ASKS.match(clause)):
                continue
            yield s.start() + a, clause


def _read(text: str, patterns, skip) -> list[dict]:
    found = []
    for at, clause in _clauses(text):
        for kind, rx in patterns:
            m = rx.search(clause)
            if not m:
                continue
            start = at + m.start() + len(m.group(0)) - len(m.group(0).lstrip(" \n\t*_#>-,\"'"))
            if not skip(text, start):
                found.append({"marker": kind, "phrase": m.group(0).strip(" \n\t*_#>-,\"'"), "at": start})
    found.sort(key=lambda f: f["at"])
    return found


def read_permission(text: str, skip=lambda text, at: False) -> list[dict]:
    """The clauses that leave the reader free to do something. ``skip(text, at)`` drops a place, such as a quotation."""
    return _read(text, _PERMISSION_RX, skip)


def read_release(text: str, skip=lambda text, at: False) -> list[dict]:
    """The clauses that free the reader from something."""
    return _read(text, _RELEASE_RX, skip)
