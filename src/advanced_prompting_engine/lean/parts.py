"""Parts: whether a text states its purpose, fallback, next step, audience, limits and context, apart from its subject.

The twelve faces read what a text is about. Six things a well-formed request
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
- ``audience``: the text says who the piece it asks for (or itself) is for: a
  named audience ("Audience: ...", "aimed at beginners"), a piece made for or
  addressed to someone ("a summary for the board", "a letter to my landlord",
  "a children's story"), what the reader is like or knows ("like I am five",
  "I am new to physics"), or what the reader can do with it ("so that new
  staff can follow it"). People who are only the subject ("why do teenagers
  sleep late") or the users of something that is not read, heard or shown ("a
  dog for someone who works") are not an audience.
- ``limits``: the text sets a bound that the answer, or the piece it asks for,
  must stay inside: an amount ("in 200 words", "keep it short", "five ideas"),
  a form ("as a table", "in bullet points", "answer yes or no"), an exclusion
  ("do not use jargon", "without spoilers") or a requirement ("it must rhyme",
  "make sure that every line ends in a question"). A number, a "must" or a
  "do not" that belongs to the subject ("why do cats not like water", "what
  must a pilot know") is not a limit.
- ``context``: the text supplies something that the answer is to work from: the
  writer's situation ("I have two dogs", "my code fails with error 404"),
  material ("this list: ...", pasted text, code), or a statement about the case
  laid down beside the request ("The library is closed on Sundays. When ...").
  A bare question, a wish that restates the request ("I want to learn
  French"), a role for the assistant and the contents of an invented piece
  ("Write a story. The hero is a baker.") are not context.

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
from bisect import bisect_right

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
    ("negative condition", rf"\bunless\b(?=[^.;:?!\n]{{0,50}}?\b(?:told|otherwise|{_REPLY}s?|{_SUBJ} names?|someone names|says|answers|replies|objects|decides|asks|tells|hears)\b)"),
    ("negative condition", r"\bif (?:not|no|nothing|none)\b"),
    # A condition on failure or absence, whatever its subject: "if the server is down",
    # "if the language lacks it", "if you do not hear back".
    ("negative condition", rf"\b(?:if|in case)\b[^.;:?!\n]{{1,60}}?\b(?:{_FAILS})\b"),
    ("negative condition", r"\bwhen (?:none|nothing)\b"),
    # What follows from leaving it: "doing nothing keeps the old price", "if you skip it, the page still works".
    ("negative condition", r"\b(?:doing|saying) nothing\b(?= \w+s\b)|\bif you (?:do nothing|say nothing|skip|ignore)\b"),
    ("negative condition", rf"\b(?:absent|without) (?:an?|any|your|his|her|their) {_REPLY}s?\b"),
    # "By default, ..." opens a clause; "it is off by default" only describes a setting.
    ("stated default", r"(?:^|(?<=[.;:!?(,\n])\s*)by default\b"),
    ("stated default", r"\b(?:my|our|the|your) default\b(?=\s+(?:is|will|would|stays|remains)\b|\s*[:,])"),
    ("stated default", r"(?:^|\n)\s*[*_#-]*\s*default\s*[*_]*\s*:"),
    ("stated default", r"\bfall ?back\b"),
    ("waiting default", r"\buntil (?:you|he|she|they|someone|then|told)\b"),
    # "Until it is made, every run ends red": the state that holds until the act is done.
    ("waiting default", r"(?:^|(?<=[.;:!?\n])\s*)until (?:it|this|that|they|these) (?:is|are) (?:made|done|fixed|answered|decided|approved|merged|released)\b"),
    ("waiting default", r"\b(?:in the meantime|meanwhile)\b"),
    ("waiting default", rf"\b{_SUBJ}(?:'ll| will| would| shall) (?:wait|hold|keep|leave|stay|pause)\b"),
    # Something waits on the reader's word: "the merge waits for an answer", "held for your reply".
    ("waiting default", rf"\b(?:waits?|waiting|held|holds?) (?:for|on) (?:an?|your|his|her|their|the) {_REPLY}s?\b"),
    # Not "stays as it is in either case", which is said of every answer.
    ("status quo", r"\b(?:stays|remains|stay|remain|is left|are left) (?:as (?:it is|they are|is)|unchanged|in place|on hold)\b(?! (?:in (?:either|any|both) cases?|either way|whatever|regardless)\b)"),
    # "The error remains until the repair runs".
    ("status quo", r"\b(?:stays|remains|stay|remain)\b[^.;:?!\n]{0,60}?\buntil\b"),
    ("status quo", r"(?:^|(?<=[.;:!?\n])\s*)on hold\b"),
    # "Nothing changes" as a clause of its own. After a colon it labels an option's
    # effect ("no: keep it; safe: nothing changes"), and "it changes nothing" says an
    # action is harmless; neither says what happens without an answer.
    ("status quo", r"(?<!:\s)(?<!:)\bnothing (?:changes|happens|runs|moves)\b"),
    ("no answer needed", rf"\bno {_REPLY}s? (?:is |are )?(?:needed|required|necessary)\b"),
    ("no answer needed", r"\b(?:no action|nothing) (?:is )?(?:needed|required)\b"),
    # "Nothing needs you", "it needs nothing from you", "nothing for you to do".
    ("no answer needed", r"\bnothing (?:needs|requires) (?:you|him|her|them)\b|\bneeds? nothing from\b|\bnothing for (?:you|him|her|them) to do\b"),
    ("no answer needed", r"\bnothing (?:more )?(?:is )?(?:asked|needed|required|wanted) (?:of|from) (?:you|him|her|them)\b|\bnothing from (?:you|him|her|them) is (?:needed|required)\b"),
    ("no answer needed", r"(?:^|(?<=[.;!?\n])\s*)nothing (?:for you )?to (?:answer|do|decide)\b"),
    ("no answer needed", r"\bfyi\b|\bfor your information\b|\bfor information only\b"),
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

# Pieces that are read, heard, watched or shown, and the people they are shown to.
_PIECE = (
    r"(?:reports?|summary|summaries|pages?|guides?|notes?|e-?mails?|letters?|messages?|posts?|blogs?|articles?|essays?|"
    r"stor(?:y|ies)|tweets?|poems?|songs?|jokes?|monologues?|speech(?:es)?|toasts?|eulog(?:y|ies)|cards?|comments?|repl(?:y|ies)|"
    r"documents?|docs|documentation|manuals?|slides?|decks?|presentations?|talks?|lectures?|videos?|podcasts?|"
    r"brief(?:ing)?s?|memos?|explanations?|explainers?|overviews?|introductions?|tutorials?|lessons?(?: plans?)?|"
    r"instructions|walkthroughs?|diagrams?|posters?|write-?ups?|announcements?|newsletters?|handouts?|proposals?|"
    r"descriptions?|quiz(?:zes)?|books?|textbooks?|course|courses|workshops?|pitch|press release|advert(?:isement)?s?)"
)
_ADDRESSED = r"(?:e-?mails?|letters?|messages?|notes?|cards?|memos?|toasts?|speech(?:es)?)"
_PERSON = (
    r"(?:readers?|audiences?|viewers?|listeners?|beginners?|novices?|newcomers?|strangers?|lay(?:m[ae]n|persons?|people)|"
    r"someone|somebody|anyone|anybody|people|persons?|child(?:ren)?|kids?|toddlers?|teen(?:ager)?s?|adults?|students?|pupils?|"
    r"class|classroom|graders?|kindergartn?ers?|undergraduates?|teachers?|professors?|parents?|patients?|customers?|clients?|"
    r"buyers?|investors?|stakeholders?|executives?|execs?|managers?|management|leaders?|board(?! games?)|committee|directors?|"
    r"boss|supervisor|employers?|recruiters?|landlord|tenants?|colleagues?|co-?workers?|teammates?|team|staff|employees?|"
    r"hires|members?|engineers?|developers?|programmers?|scientists?|designers?|analysts?|reviewers?|operators?|"
    r"admin(?:istrator)?s?|users?|visitors?|public|experts?|specialists?|professionals?|non-(?!fiction)\w+|\w+[- ]year[- ]olds?|"
    r"friends?|family|mother|mom|momma|mum|father|dad|grand\w+|wife|husband|spouse|partner|girlfriend|boyfriend|"
    r"valentine|fianc[eé]e?|son|daughter|brother|sister|niece|nephew|neighbou?rs?|army|troops|soldiers|crowd|"
    r"congregation|voters|citizens|residents)"
)
_WRITE = r"(?:write|draft|compose|explain|describe|summari[sz]e|rewrite|rephrase|narrate|teach)"
_OF = r"(?:(?:an?|the|my|our|your|his|her|their|its|any|all|some|other)\s+)?"
_OWN = r"(?:my|our|your|his|her|their|an?|the)"
# "the finance team", "a non-technical board": up to two words before the person.
_WHOM = rf"{_OF}(?:[\w.-]+\s+){{0,2}}?{_PERSON}\b(?!['’]s?\b)"

AUDIENCE_MARKERS: tuple[tuple[str, str], ...] = (
    ("named audience", r"(?:^|\n)\s*(?:[-*>#]\s*)*[*_]*\s*(?:(?:the|target|intended)\s+)*(?:audience|readers?|readership)\s*[*_]*\s*:"),
    ("named audience", r"\b(?:the|my|our|its|your|target|intended) (?:audience|readership|readers?) (?:is|are|will be|would be)\b"),
    ("named audience", rf"\b(?:aimed at|intended for|meant for|written for|addressed to|pitched at|geared (?:to|towards?)|tailored (?:to|for)) {_WHOM}"),
    # "Make it suitable for a child"; a place suitable for children is not a piece.
    ("named audience", rf"\b(?:make|keep|made) (?:it|this|them)\b[^.;:?!\n]{{0,30}}?\bfor {_WHOM}"),
    # "a summary for the board", "write it up for new hires", "a children's story".
    ("made for readers", rf"\b{_PIECE}\b[^.;:?!\n]{{0,40}}?\bfor {_WHOM}"),
    ("made for readers", rf"\b{_WRITE}\b[^.;:?!\n]{{0,60}}?\bfor {_WHOM}"),
    ("made for readers", rf"\b(?:children|kid|toddler|teen|beginner|layman|student)(?:['’]?s['’]?) {_PIECE}\b"),
    # A piece or an explanation addressed to someone: "a letter to my landlord".
    ("addressed to", rf"\b{_ADDRESSED} (?:[\w-]+ ){{0,2}}?to {_OWN} (?!following\b|other\b)\w+"),
    ("addressed to", rf"\b{_ADDRESSED} (?:\w+ )?(?:asking|telling|thanking|informing|inviting|convincing|persuading) {_OWN} \w+"),
    ("addressed to", rf"\b(?:explain\w*|describ\w+|present (?:it|this|these|the|my|our)|introduc\w+)\b[^.;:?!\n]{{0,120}}?(?<!superior )(?<!similar )(?<!compared )(?<!related )(?<!due )\bto (?:{_WHOM}|an? [\w-]+ (?:who|that)\b)"),
    ("addressed to", rf"\b(?:tell|telling|teach|teaching|show|showing|convinc\w+|persuad\w+) {_OWN} (?:[\w-]+ )?{_PERSON}\b(?!['’])(?!\s+(?:how )?to\b)"),
    # What the reader is like or knows.
    ("reader described", r"\b(?:like|as if|as though) (?:i(?:'m|’m)?(?: (?!was talking\b|am talking\b)\w+)|you (?:would to|were talking|are talking)|talking to)\b"),
    ("reader described", rf"\b(?:way|words|terms|language|level|manner) (?:that )?{_WHOM} (?:can|could|would|will|understands?)\b"),
    # The writer is the reader and says what he or she knows.
    ("reader described", r"\bi(?:'m|’m| am) (?:(?:a|an|completely|totally|very|quite|relatively|fairly|still|just|absolute|complete|total) )*(?:new to|beginner|novice|newbie|unfamiliar with|not familiar with|not (?:an? )?(?:expert|\w+ person))\b"),
    ("reader described", r"\bas an? (?:absolute |complete |total )?(?:beginner|novice|newcomer|layman|layperson|non-\w+)\b"),
    ("reader described", r"\bi (?:(?:do not|don['’]?t|barely|hardly|already|only) )?(?:know|understand) (?:about|a (?:bit|little|fair bit|lot)|the basics|nothing|very little|little|what \w+ (?:is|are|means?)|anything|much)\b"),
    ("reader described", r"\bi(?: do not|['’]ve| have| don['’]?t)?(?: have)? (?:no|little|some|any|never had) (?:prior |previous |real |formal )?(?:\w+ )?(?:experience|knowledge|background|training)\b"),
    # What the reader can do with it.
    ("reader outcome", r"\bafter reading\b"),
    ("reader outcome", rf"\bso (?:that )?(?:{_WHOM}|he|she|they) (?:can|could|will|would) (?:\w+ )?(?:read|understand|follow|see|decide|learn)\b"),
)

_NUMBER = (
    r"(?:\d[\d,]*(?:\s*(?:-|–|to|or)\s*\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|"
    r"thirty|fifty|a hundred|a single|a couple of|a few)"
)
_UNIT = r"(?:words?|characters?|letters?|sentences?|paragraphs?|lines?|pages?|bullets?(?: points?)?|stanzas?|verses?|tokens?|syllables?|tweets?)"
_BOUND = r"(?:at most|at least|no more than|no longer than|not more than|not longer than|no less than|no fewer than|less than|fewer than|more than|under|up to|maximum(?: of)?|max|minimum(?: of)?|exactly|only|within|about|around|approximately|roughly)"
# What is asked for by the item: "give me five ideas", "list 10 reasons".
_ASK = r"(?:give|list|name|write|suggest|provide|generate|create|find|recommend|propose|tell|show|make|come up with|think of|share|offer|describe|brainstorm|produce|explain|summari[sz]e|retrieve|want|need)"
_FORM = (
    r"(?:(?:markdown |html |numbered |bulleted |bullet[- ]point(?:ed)? |two-column |comparison |short |simple )*"
    r"(?:table|lists?|bullets?|bullet[- ]points?|json|yaml|xml|csv|markdown|latex|haikus?|sonnets?|limericks?|rhymes?|"
    r"poem|dialogue|outline|essay|email|letter|tweet|code block|q&a|steps))"
)
# Orders to the assistant about its answer.
_DO = (
    r"(?:use|using|include|including|mention|mentioning|add|adding|write|writing|give|giving|explain|explaining|repeat|repeating|"
    r"say|saying|refer|referring|make|making|tell|telling|provide|providing|list|listing|answer|answering|respond|responding|"
    r"reply|replying|show|showing|assume|assuming|suggest|suggesting|output|return|start|end|exceed|exceeding|forget|"
    r"ask|asking|break|change|changing|describe|describing|reveal|revealing|talk|talking|be|go)"
)

LIMIT_MARKERS: tuple[tuple[str, str], ...] = (
    # "in 200 words", "at most three paragraphs", "a 10-line poem".
    ("amount", rf"\b(?:in|{_BOUND})\s+(?:{_BOUND}\s+)?{_NUMBER}(?:\s+\w+)?\s+{_UNIT}\b"),
    ("amount", rf"\b{_NUMBER}[- ]{_UNIT}(?:[- ]long)?\b(?=\s+(?:\w+\s+)?(?:{_PIECE})\b)"),
    ("amount", rf"\b{_NUMBER}\s+{_UNIT}\s+(?:or less|or fewer|long|max(?:imum)?|minimum|each|at most|in length)\b"),
    ("amount", rf"(?:^|(?<=[.;:!?,\n])\s*|\b(?:please|you|and|then|i) ){_ASK}\s+(?:me\s+|us\s+)?(?:(?:a list of|the|my|some|top|up to|at least|at most|exactly|about|only|just)\s+)*(?!one\b){_NUMBER}\s+(?!of (?!the\b))\w+"),
    ("amount", rf"\blists? of (?:(?:the|top|at least|at most|exactly|about) )*{_NUMBER}\b"),
    # "write a short story"; a short story the writer is planning is the subject.
    ("amount", rf"\b{_ASK}\b[^.;:?!\n]{{0,40}}?\b(?:an?|some|the|very) (?:very )?(?:short|brief|concise|quick|one-\w+) (?!attention\b|term\b|time\b)\w+"),
    ("amount", rf"\b(?:in|with|as) (?:an? )?(?:very )?(?:short|brief|concise|quick) {_PIECE}\b"),
    ("amount", r"\b(?:please |can you |could you |^)(?:briefly|concisely|succinctly)\b"),
    ("amount", r"\bin (?:great |more |full |some )?details?\b|\bdetailed (?:answer|response|explanation)\b"),
    ("amount", rf"\bin (?:{_BOUND} )?{_NUMBER} (?:steps?|parts?|columns?)(?: or (?:less|fewer))?\b(?=\s*(?:[.;!\n]|$))"),
    ("amount", rf"\btakes? (?:{_BOUND} )?(?:an?|{_NUMBER}) (?:minutes?|hours?|days?)\b|\b(?:under|less than|no more than|up to|below) (?:[$€£]\s?\d|\d+ ?(?:dollars|euros|pounds|usd|eur))"),
    ("amount", r"\b(?:keep|make) (?:it|this|them|your \w+|the \w+) (?:\w+ )?(?:short|brief|concise|simple|succinct|long|to)\b"),
    ("amount", r"\b(?:be|very|answer|respond|explain|summari[sz]e)(?: \w+){0,2} (?:brief|briefly|concise|concisely|succinct|succinctly)\b|\bin (?:short|brief|a nutshell|a few (?:words|sentences|lines|paragraphs))\b"),
    ("amount", rf"\b(?:with|has|have|of) (?:at least|at most|exactly|no more than|up to|a (?:maximum|minimum|length) of) {_NUMBER}\b"),
    # The shape of the answer.
    ("form", rf"\b(?:as|in|into|using|with)\s+(?:the form of\s+|the format of\s+|the style of\s+)?(?:an?\s+)?{_FORM}(?:\s+(?:format|form))?\b"),
    ("form", r"\bstep[- ]by[- ]step\b"),
    ("form", r"\b(?:in|use|using|with) (?:the )?(?:following |this )(?:\w+ )?(?:format|structure|template|form|style)\b|\bformat(?:ted)? (?:it|this|them|the \w+|your \w+) (?:as|in|like|with)\b"),
    ("form", r"\b(?:answer|respond|reply)(?: \w+){0,2} (?:with|yes or no|only|in)\b"),
    ("form", r"\bin (?:very )?(?:plain|simple|easy|layman'?s?),? (?:\w+ )?(?:language|terms|words|english)\b"),
    ("form", r"\bin the (?:writing )?(?:style|manner|voice) of\b|\bin (?:an? )?[\w-]+(?:['’]s)? style\b"),
    ("form", r"\bin (?:the )?(?:first|second|third|last) (?:column|paragraph|line|section|sentence)\b"),
    ("form", r"\bin (?:\w+ )?(?:alphabetical|chronological|ascending|descending|reverse|random) order\b|\b(?:ordered|sorted|sort (?:it|them|the \w+)|grouped) by\b"),
    # What the answer must leave out.
    ("exclusion", rf"(?:^|(?<=[.;:!?,(\n])\s*|\b(?:please|but|and|also|so) )(?:do not|don['’]?t|never|avoid)\s+(?:\w+ly\s+)?{_DO}\b"),
    ("exclusion", r"(?:^|(?<=[.;:!?,(\n])\s*|\b(?:please|but|and) )avoid\b"),
    ("exclusion", r"\bwithout (?:using|mentioning|including|repeating|explaining|giving|revealing|any (?:explanation|comments?|jargon|spoilers|code))\b"),
    ("exclusion", r"(?:^|(?<=[.;:!?,(\n])\s*|\b(?:and|but|with) )no (?:more than|jargon|spoilers|explanations?|code|comments|emojis?|markdown|other|need to explain)\b"),
    # What the answer must hold.
    ("requirement", r"(?<!\bi )(?<!\bto )(?:\bmake sure|\bbe sure|\bensure)(?: that)?\s+(?:to|it|the|you|each|every|all|that|your|they|there)\b"),
    ("requirement", rf"\b(?:it|they|the (?:\w+ )?{_PIECE}|the answer|the response|each \w+|every \w+)\s+(?:must|should|has to|have to|needs to|need to)\b"),
    ("requirement", r"\byou must\b|\bthe \w+ (?:must|should) (?:be|have|not|only|include|contain|use|start|end)\b(?=[^?\n]*(?:[.!\n]|$))"),
    ("requirement", r"\bi (?:do not|don['’]?t) want (?!to know\b)\w+|\btake into account\b"),
    ("requirement", r"\b(?:please |and |also )(?:provide|give|add|show)(?: me)? (?:some |an? |\w+ )?(?:examples?|sources|references|citations|links)\b"),
    ("requirement", r"(?:^|(?<=[.;:!?,(\n])\s*|\b(?:please|and|also) )(?:only )?(?:include|use only|only use|mention|cite)\b"),
    ("requirement", rf"\b(?:{_PIECE}|recipes?|function|program|script|code|plan|response|answer|list)\s+(?:that|which)\s+(?:only )?(?:includes?|contains?|uses?|has|mentions?|starts?|ends?|rhymes?)\b"),
    ("requirement", r"\b(?:and|also|please|to) (?:state|say|mention|note) that\b"),
    ("requirement", r"\b(?:and|also|please|you) includ(?:e|ing)\b"),
    # The writer's own means bound what may be suggested: "the only tool I have is a ruler".
    ("requirement", r"\bthe only \w+ (?:that )?i (?:have|own|can use)\b|(?<!\bif )\bi (?:also )?(?:only have|can only use)\b|\bwith only\b"),
)

# A clause of its own, not a question or a condition: "I have two dogs", not "if I have", "do I have", "that I have".
_CLAUSE = (
    r"(?:^|(?<=[.;:!?,(\n])\s*|(?<=[.;:!?,(\n]) ?[*_-]+\s*|\b(?:and|but|because|since|so|as|hi|hello|hey|currently|now|today|yesterday|recently|lately|also|"
    r"given that|while|although|though) )"
)
# What only restates the request: "I want to", "I need a recipe", "I am looking for", "I have a question".
_REQUESTING = (
    r"(?:am |['’]m )?(?:just |really |also |only |now |currently |very |a bit |a little )*(?:want(?:ed|ing)?|wants|need(?:ed|ing)?|(?:woul|['’])d (?:like|love|appreciate|want|prefer|be)|wish|hope|hoping|"
    r"looking (?:for|to)|look(?:ing)? forward|trying to (?:find|understand|figure|learn|decide)|seeking|searching for|wondering|wonder|curious|interested|asking|ask|"
    r"sure|unsure|think|believe|feel like|guess|mean|love you|hate you|thank|appreciate|will (?:give|provide|send|ask|tell|write|type)|(?:have|['’]ve|got|have got) (?:a|some|an|one|this) (?:\w+ )?(?:questions?|request|idea)|"
    r"(?:do not|don['’]?t) (?:want|need|understand|know (?:how|what|why|where|if|whether)|think|care)|can|could|should|may|might|must|would|shall|was wondering|['’]ll|will)\b"
)
_MATERIAL = (
    r"(?:text|passage|paragraph|sentences?|article|essay|e-?mail|message|letter|code|snippet|function|script|program|json|yaml|csv|xml|html|sql|data(?:set)?|table|list|"
    r"numbers|words|lyrics|poem|story|excerpt|quote|statement|conversation|transcript|dialogue|review|abstract|log|error|output|input|example|problem|question|scenario|"
    r"information|facts|context|details|instructions|equation|recipe|ingredients|notes|draft|resume|options|items|description|schema|riddle|puzzle|prompt)"
)

CONTEXT_MARKERS: tuple[tuple[str, str], ...] = (
    # The writer's own circumstances: "I have two dogs", "we are a team of five", "I'm giving a talk tomorrow".
    ("situation", rf"{_CLAUSE}(?:i|we)(?: (?:just|also|only|already|currently|recently|often|always|usually|never|still|now|sometimes))?(?: |(?=['’]))(?!{_REQUESTING})(?:am|are|was|were|have|had|['’](?:m|re|ve|d)|live|work|own|run|got|get|keep|use|study|play|cannot|can['’]?t|do not|don['’]?t|did not|didn['’]?t|haven['’]?t|\w+ed|bought|made|built|wrote|found|lost|left|took|began|read|went|came|thought|met|spent|grew|know|make|teach|suffer|feel|see|keep|like|love|hate)\b"),
    # "My code fails", "our landlord has refused", as a statement.
    ("situation", rf"{_CLAUSE}(?:my|our) (?!(?:first|next|question|request|goal|aim)\b)(?:[\w'’-]+ ){{1,4}}?(?:is|are|was|were|has|have|had|does|do|did|keeps?|needs?|wants?|says?|said|likes?|loves?|hates?|won['’]?t|can['’]?t|cannot|doesn['’]?t|don['’]?t|\w+ed|fails|asks|thinks|works|lives|gets|got|went|came|told|gave|looks)\b"),
    # Material given: pasted text after a colon, code, "here is my essay", "given the numbers 3, 8".
    ("material", r"```"),
    ("material", rf"\bhere(?:['’]s| is| are)\b[^.;?!\n]{{0,60}}?\b{_MATERIAL}\b"),
    ("material", rf"\b(?:following|this|these|below)\s+(?:[\w-]+\s+){{0,3}}?{_MATERIAL}\b[^.?!\n]{{0,60}}?:\s*\S+(?:\s+\S+){{2}}"),
    # A list of points after a colon is mostly what the answer must do, so only running text counts.
    ("material", r":[ \t*_]*\n+(?!\s*(?:[-*•]|\d+[.)]))(?:\s*\S+){12}"),
    ("material", r":\s*[\"“][^\"”\n]{12,}[\"”]"),
    ("material", r"[\"“][^\"”\n]{70,}[\"”]"),
    ("material", r"(?:^|(?<=[.;:!?,\n])\s*)(?:given|consider)\s+(?:that|the|a|an|this|these|two|three|\w+ =)\b"),
    ("material", rf"(?:^|\n)\s*(?:[*_#-]\s*)*(?:{_MATERIAL}|background|q|a|user)\s*[*_]*\s*:\s*\S+(?:\s+\S+){{2}}"),
    ("material", r"[\[{(]\s*[\"']?[\w.]+[\"']?(?:\s*[,:]\s*[\"']?[\w.]+[\"']?){3,}\s*[\]})]"),
    ("material", r"\b(?:def|function|class|public|void|int|const|var|let) \w+\s*[({=]|\bSELECT\b.+\bFROM\b|#include"),
)
# A statement about the case, beside the request: "The library is closed on Sundays."
_STATEMENT = re.compile(
    r"(?!(?i:what|who|whom|whose|which|when|where|why|how|is|are|was|were|do|does|did|can|could|will|would|should|shall|may|might|has|have|had|am|"
    r"please|you|your|i|i['’]\w+|ideally|want|assume|it should|it must|this should|the (?:\w+ ){1,3}?(?:should|must|shall|needs?|has to|have to|will)|each|every|make|also|then|let|thank|thanks|there is no (?:right|wrong)|"
    r"if|imagine|act|pretend|suppose)\b)"
    r"(?:the|a|an|this|that|these|those|there|he|she|they|it|some|many|most|one|two|three|in|on|at|after|during|since|[A-Z][\w'’-]*|[\w'’-]+s)\b"
    r"[^?!\n]*?\s(?:is|are|was|were|has|have|had|does|did|became|said|says|claims?|states?|costs?|contains?|takes?|gives?|gets?|goes|went|picks?|buys?|sells?|lives?|left|made|wants?|knows?|works?|started|begins?)\b"
    r"[^?!\n]*$",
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
    ("under way", r"\b(?:(?:is|are) (?:under ?way|in progress|starting)|(?:already|now) under ?way)\b"),
    # "I'm having it reviewed now".
    ("under way", r"\b(?:i|we)(?:'m| am|'re| are) (?:now |already |still )?(?!asking\b|going\b)\w+ing\b(?=[^.;:?!\n]{0,60}?\bnow\b)|\b(?:i|we)(?:'m| am|'re| are) (?:now|already|still) (?!asking\b|going\b)\w+ing\b"),
    # "Stage 4 starting." as a clause of its own.
    ("under way", r"\bstarting(?: now)?(?=\s*(?:[.;\n]|$))"),
    ("scheduled", rf"(?:^|(?<=[.;\n])\s*)[*_-]*\s*(?:next(?: (?!to\b)\w+)?|what (?:happens|comes|follows) (?:now|next)|{_DAY})\s*[*_]*\s*:"),
    # "Next report in two hours", "Round 27 starts the count".
    ("scheduled", r"\bnext \w+ (?:in (?:about |around )?(?:\d|an?\b|one|two|three|four|five|six)|at \d|tomorrow|tonight)"),
    ("scheduled", r"\b(?:round|stage|phase|step|part|batch|wave|sprint|week|day) \d+ (?:starts|begins|follows|turns to|comes next|is next)\b"),
    ("scheduled", r"\b(?:goes|go) (?:live|out) (?:with|in|on|at|tomorrow|tonight|after|when|once)\b"),
    ("scheduled", r"\bfollows? (?:after|in|at|once|when|tomorrow|tonight|next)\b"),
    ("queued", r"\bfiled\s+(?:as|for(?! \w+ \d))\b|\b(?:queued|scheduled)\s+(?:as|for)\b|\b(?:queued|scheduled)\s+to\s+\w+"),
    # "The two leftovers each have their own ticket".
    ("queued", r"\b(?:has|have|under|gets?) (?:its|their) own (?:tasks?|tickets?|issues?|cards?)\b"),
)
# A step that waits on the reader, or is only offered, is not a commitment.
_ON_READER = re.compile(
    r"\bif\b|\bunless\b|\b(?:once|when|after|as soon as|until|on|upon|with|without)\b[^.;:?!\n]{0,40}?\b(?:you|your)\b|"
    r"\b(?:say|reply|answer|confirm|approve|tell me|let me know)\b[^.;?!\n]{0,40}?\band (?:i|we)\b",
    re.IGNORECASE,
)
# "- yes: ...", "No, keep it ...", "later: I will do it myself": a line that offers an answer.
_OPTION_LINE = re.compile(r"\s*(?:[-*]\s+)?(?:or\s+)?[\"'*]*(?:(?:yes|no|option \w+)\s*:|(?:later|wait|hold|keep)\s*:)", re.IGNORECASE)
# "No, keep it as it is." offers an answer; what follows in the same paragraph ("Yes, I agree. I will send it.") does not.
_OPTION_OPENING = re.compile(r"\s*(?:[-*]\s+)?(?:or\s+)?[\"'*]*(?:yes|no|option \w+)\s*,", re.IGNORECASE)
# "keep: leave it until spring [cheaper, slower]": a labelled answer with a note in brackets at its end.
_NOTED_OPTION = re.compile(r"\s*(?:[-*]\s+|\d+[.)]?\s+)?[\"'*]*[\w' -]{1,40}:\s[^\n]*\[[^\]\n]*\]?[\"'*;. ]*$")
# "No round is running", "what is running": nothing is said to go on.
_DENIED = re.compile(r"\b(?:no|none|nothing|what|which|whether|not|never)\b[^,;:]{0,40}$", re.IGNORECASE)

_PURPOSE = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in PURPOSE_MARKERS)
_FALLBACK = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in FALLBACK_MARKERS)
_AUDIENCE = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in AUDIENCE_MARKERS)
_LIMITS = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in LIMIT_MARKERS)
_CONTEXT = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in CONTEXT_MARKERS)
_NEXT_STEP = tuple((kind, re.compile(p, re.IGNORECASE)) for kind, p in NEXT_STEP_MARKERS)


def _sentence(text: str, at: int) -> tuple[int, int]:
    """The bounds of the sentence (or line) that holds offset ``at``."""
    start = max(0, *(m.end() for m in re.finditer(r"[.;?!][*_\"')]*(?=\s)|\n", text[:at])), 0)
    end = re.compile(r"[.;?!][*_\"')]*(?=\s|$)|\n").search(text, at)
    return start, end.end() if end else len(text)


def _offered(text: str, at: int) -> bool:
    """Whether ``at`` lies in an answer that the text offers to its reader."""
    start = text.rfind("\n", 0, at) + 1
    line = text[start:].split("\n", 1)[0]
    if _OPTION_LINE.match(line) or _NOTED_OPTION.match(line):
        return True
    return bool(_OPTION_OPENING.match(line)) and not re.search(r"[.;?!]\s", text[start:at])


def _quoted(text: str, at: int) -> bool:
    """Whether ``at`` lies inside double quotation marks opened on its own line."""
    before = text[text.rfind("\n", 0, at) + 1 : at]
    return before.count('"') % 2 == 1 or before.count("“") > before.count("”")


def _own_step(text: str, at: int) -> bool:
    """Whether the step at ``at`` is the writer's own, not offered, asked or quoted."""
    start, end = _sentence(text, at)
    sentence = text[start:end]
    if sentence.rstrip(" \n*_\"')").endswith("?") or _ON_READER.search(sentence):
        return False
    if _offered(text, at):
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


_REQUEST_VERB = re.compile(
    r"(?:write|create|give|tell|explain|describe|list|make|generate|provide|show|help|summari[sz]e|find|compare|name|design|suggest|"
    r"translate|rewrite|compose|draft|identify|discuss|define|use|include|add|answer|respond|reply|do|don['’]?t|build|implement|calculate|solve)\b",
    re.IGNORECASE,
)


# A piece whose own contents the sentences after the request describe: "Write a story. The hero is a baker."
_INVENTED = re.compile(
    r"\b(?:write|create|generate|compose|make|draft|tell|imagine)\b[^.?!\n]*?\b(?:story|stories|tale|poem|script|scene|dialogue|conversation|play|sketch|novel|song|lyrics|"
    r"screenplay|character|game|fan ?fiction|joke|haiku|sonnet|limerick|adventure)\b",
    re.IGNORECASE,
)
_ORDER = re.compile(r"\b(?:should|must|shall|needs? to|has to|have to|your task|you)\b", re.IGNORECASE)


def _background(text: str) -> list[dict]:
    """The statements that are laid down beside a request, each as a marker."""
    found, asks, invented = [], False, False
    for m in re.finditer(r"[^.?!\n]+(?:\.(?=\S)[^.?!\n]*)*[.?!]*", text):
        body = m.group(0).strip(" \t*_#>-\"'")
        if not body:
            continue
        invented = invented or bool(_INVENTED.search(body))
        if body.endswith("?") or _REQUEST_VERB.match(body) or re.search(r"\b(?:please|can you|could you|i (?:want|need|would like))\b", body, re.I):
            asks = True
        elif body.endswith(".") and len(body.split()) >= 4 and not invented and not _ORDER.search(body) and _STATEMENT.match(body):
            found.append({"marker": "background", "phrase": body, "at": m.start() + m.group(0).index(body)})
    return found if asks else []


def _in_option_note(text: str, at: int) -> bool:
    """Whether ``at`` is in the bracketed note that follows an answer option ("keep it [... until then]").

    The bracket has words before it on its line; a line that is itself bracketed is ordinary text.
    """
    line = text[text.rfind("\n", 0, at) + 1 : at]
    opened = line.rfind("[")
    return opened > line.rfind("]") and bool(line[:opened].strip())


# Many markers begin "at the start of a line, after any blank space", and a pattern tries that anew from every
# blank character of a run. Runs are therefore shortened before matching: 2,000 blank lines took minutes.
_BLANK_RUN = re.compile(r"\s{9,}")


def _shorten_blank_runs(text: str) -> tuple[str, list[tuple[int, int]]]:
    """``text`` with each long run of blank space cut to at most nine characters, and where characters were cut.

    The cuts are ``(offset in the shortened text, characters cut before it)``. A run that holds a line break keeps one.
    """
    pieces, cuts, done, length, cut = [], [], 0, 0, 0
    for m in _BLANK_RUN.finditer(text):
        run = m.group(0)
        kept = run[:4] + ("\n" if "\n" in run[4:-4] else "") + run[-4:]
        pieces += [text[done : m.start()], kept]
        length += m.start() - done + len(kept)
        cut += len(run) - len(kept)
        cuts.append((length - 4, cut))
        done = m.end()
    return "".join([*pieces, text[done:]]), cuts


def _restore(part: dict, given: str, shortened: str, cuts: list[tuple[int, int]]) -> None:
    """Make each marker's offset and phrase those of the text as it was given."""
    starts = [at for at, _ in cuts]

    def original(at: int) -> int:
        i = bisect_right(starts, at)
        return at + cuts[i - 1][1] if i else at

    for marker in part["markers"]:
        # The offset is where the match begins, which can be blank space before the phrase.
        first = shortened.index(marker["phrase"], marker["at"])
        marker["phrase"] = given[original(first) : original(first + len(marker["phrase"]) - 1) + 1]
        marker["at"] = original(marker["at"])


def _part(text: str, markers) -> dict:
    found = [m for m in _find(text, markers) if not _in_option_note(text, m["at"])]
    return {"stated": bool(found), "markers": found}


def read_parts(text: str) -> dict:
    """Whether ``text`` states its purpose, fallback, next step, audience, limits and context, with the markers found.

    Returns ``purpose``, ``fallback``, ``next_step``, ``audience``, ``limits`` and ``context`` (each
    ``stated`` and ``markers``), a one-line ``line``, and the ``engine`` version. Raises ``ValueError`` on a
    text that is not a string.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    given_text = text
    text, cuts = _shorten_blank_runs(text)
    purpose = _part(text, _PURPOSE)
    fallback = _part(text, _FALLBACK)
    # What an offered answer or a quotation says is not what the text itself says will happen.
    kept = [m for m in fallback["markers"] if not _offered(text, m["at"]) and not _quoted(text, m["at"])]
    fallback = {"stated": bool(kept), "markers": kept}
    steps = [m for m in _find(text, _NEXT_STEP) if _own_step(text, m["at"])]
    next_step = {"stated": bool(steps), "markers": steps}
    audience = _part(text, _AUDIENCE)
    limits = _part(text, _LIMITS)
    given = [m for m in _find(text, _CONTEXT) + _background(text) if not _in_option_note(text, m["at"])]
    given.sort(key=lambda m: m["at"])
    context = {"stated": bool(given), "markers": given}
    if cuts:
        for part in (purpose, fallback, next_step, audience, limits, context):
            _restore(part, given_text, text, cuts)
    return {
        "engine": __version__,
        "purpose": purpose,
        "fallback": fallback,
        "next_step": next_step,
        "audience": audience,
        "limits": limits,
        "context": context,
        "line": _line(purpose, fallback, next_step, audience, limits, context),
    }


def _line(purpose: dict, fallback: dict, next_step: dict, audience: dict, limits: dict, context: dict) -> str:
    def say(name, part):
        if not part["stated"]:
            return f"{name}: not stated"
        first = part["markers"][0]
        return f'{name}: stated ("{first["phrase"]}")'

    line = f"{say('purpose', purpose)}; {say('fallback', fallback)}"
    # Named only when stated: most requests owe no next step, and many are for the reader alone.
    for name, part in (("next step", next_step), ("audience", audience), ("limits", limits), ("context", context)):
        if part["stated"]:
            line = f"{line}; {say(name, part)}"
    return line
