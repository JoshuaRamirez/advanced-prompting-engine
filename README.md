# Advanced Prompting Engine

[![CI](https://github.com/JoshuaRamirez/advanced-prompting-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/JoshuaRamirez/advanced-prompting-engine/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/advanced-prompting-engine)](https://pypi.org/project/advanced-prompting-engine/)
[![Python](https://img.shields.io/pypi/pyversions/advanced-prompting-engine)](https://pypi.org/project/advanced-prompting-engine/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A general-purpose engine for **prompt inference** and **philosophically grounded measurement**, for generating and inferring prompts anywhere. Give it a prompt and it infers what the prompt is reaching for, measures that across 12 philosophical dimensions, and shows the words behind each score. Give it an intent and it returns a construction basis to build a prompt from.

It works the same for any prompt, in any setting: a request to a coding agent, a brief for a writer, a question to a search system, a system prompt under review. Nothing in it is tied to one application.

- **Inference:** which dimensions a prompt leans on, which it leaves out, and how its context shifts that (`read_lean`).
- **Measurement:** a position, weight and confidence on each of the 12 faces, with the prompt's own words as grounds (`read_lean`, `create_prompt_basis`).
- **Generation:** the dimensional foundation for building a prompt (active constructs, spectrum opposites, tensions, gems, spokes, harmonization pairs and construction questions), so construction is principled rather than heuristic (`create_prompt_basis`, `interpret_basis`).

The engine does not write prompts itself. It reads them and gives you the measured basis to write them from.

## Quick Start

```bash
# Install
pip install advanced-prompting-engine

# Or run directly via uvx
uvx advanced-prompting-engine
```

### MCP Configuration

Add to your `.mcp.json`:

```json
{
  "mcpServers": {
    "advanced-prompting-engine": {
      "command": "uvx",
      "args": ["advanced-prompting-engine"]
    }
  }
}
```

### Optional Cloud Embeddings

By default, the engine runs offline using pre-computed BGE 1024d artifacts with no API keys and no extra dependencies. To opt into live cloud embeddings, install the provider extra (`[openai]` or `[gemini]`) and set environment variables:

```bash
pip install "advanced-prompting-engine[openai]"
# or
pip install "advanced-prompting-engine[gemini]"
```

| Environment Variable | Options / Default | Description |
|---|---|---|
| `APE_EMBEDDING_PROVIDER` | `local` (default), `openai`, `gemini` | Embedding provider for Stage 1 intent parsing |
| `APE_OPENAI_API_KEY` / `OPENAI_API_KEY` | — | OpenAI API key (when provider is `openai`) |
| `APE_OPENAI_MODEL` / `APE_OPENAI_DIMENSIONS` | `text-embedding-3-large` / `3072` | OpenAI model and output dimensions |
| `APE_GEMINI_API_KEY` / `GEMINI_API_KEY` / `GOOGLE_API_KEY` | — | Gemini API key (when provider is `gemini`) |
| `APE_GEMINI_MODEL` / `APE_GEMINI_DIMENSIONS` | `gemini-embedding-001` / `2048` | Gemini model and output dimensions |
| `APE_EMBEDDING_TIMEOUT` | `5.0` | API timeout in seconds before falling back to local BGE |

## What It Does

The engine positions your intent in a 12-dimensional philosophical manifold:

| Face | Sub-dimensions | Phase |
|---|---|---|
| Ontology | Particular ↔ Universal, Static ↔ Dynamic | Comprehension |
| Epistemology | Empirical ↔ Rational, Certain ↔ Provisional | Comprehension |
| Axiology | Absolute ↔ Relative, Quantitative ↔ Qualitative | Comprehension |
| Teleology | Immediate ↔ Ultimate, Intentional ↔ Emergent | Comprehension |
| Phenomenology | Objective ↔ Subjective, Surface ↔ Deep | Comprehension |
| Ethics | Deontological ↔ Consequential, Agent ↔ Act | Evaluation |
| Aesthetics | Autonomous ↔ Contextual, Sensory ↔ Conceptual | Evaluation |
| Praxeology | Individual ↔ Coordinated, Reactive ↔ Proactive | Application |
| Methodology | Analytic ↔ Synthetic, Deductive ↔ Inductive | Application |
| Semiotics | Explicit ↔ Implicit, Syntactic ↔ Semantic | Application |
| Hermeneutics | Literal ↔ Figurative, Author-intent ↔ Reader-response | Application |
| Heuristics | Systematic ↔ Intuitive, Conservative ↔ Exploratory | Application |

Each face is a 12x12 grid of 144 epistemic observation points. Position determines classification (corner/midpoint/edge/center), potency, and spectrum membership. The 12 faces are organized as 6 complementary pairs (cube model) with harmonization through shared surfaces. The engine computes tensions via positional correspondence, gems (inter-face integrations) with cube tier modulation, spokes (per-face behavioral signatures), and a central gem coherence score.

## What the numbers mean

Read the scores as the engine computes them, not as amounts:

- **Face weights are ranks within one prompt.** The 12 face scores of a prompt are rescaled within that prompt to `0.1 + 0.9 × norm`, multiplied by `0.7 + 0.3 × confidence`, and clamped to [0.1, 1]. So every prompt has some face near 0.1, and 0.1 means "lowest in this prompt", not "absent". To compare two prompts, compare their positions, or use `explore_space` with `triangulate`, rather than subtracting weights.
- **Low confidence means unplaced.** A face the engine cannot place from the words is filled near the centre of its grid, position (5, 5), with weight 0.1. Report such a face as unplaced, not as a finding.
- **Grounds say why.** A face's grounds are the prompt words that pull its score up. A face with no grounds has nothing in the words arguing for it (`unmatched` in a lean reading).
- **Stance as well as attention.** Each face has two axis positions (24 in all), so a reading says which way a prompt leans on a dimension, not only how much it attends to it.
- **What it does not measure.** It sees words, not timing or length, so it says nothing about pace; and its profiles are philosophical, not topical, so two prompts on one topic can read very differently.

## Tools

| Tool | Purpose |
|---|---|
| `create_prompt_basis` | Primary — intent or coordinate in, construction basis out |
| `interpret_basis` | Interpretation — plain-language reading of a construction basis |
| `explore_space` | Expert — graph traversal, stress testing, triangulation |
| `extend_schema` | Authoring — add constructs and relations with contradiction detection |
| `read_lean` | Fast — one-line reading of the dimensions a prompt leans on and neglects, raw and expanded with its context |
| `read_drift` | Fast — how far a piece of writing has drifted from its brief, and which dimensions it dropped or added |
| `read_readout` | Fast — a prompt's lean with each face's stance, how focused it is, and the foundations it is missing |
| `read_parts` | Fast — whether a text states its purpose, its fallback, its next step, its audience, the limits it sets and the context it supplies, read from grammatical markers apart from its subject |
| `read_trajectory` | Fast — a thread of prompts in order: its signature, each step's drift from the thread before it, and the faces rising and falling |
| `store_measure` | Fast — measure one prompt and keep it in a named thread of the server's measurement store (no text kept) |
| `store_trajectory` | Fast — a kept thread's trajectory, as `read_trajectory` gives it, without re-reading the texts; no thread lists the threads |

## Leans: reading a prompt with its context (0.10.0)

A short prompt ("clear unblocked work") gives the engine too few words to read. A lean
reading expands the prompt with the context it was said in, then reads both:

```
ape-lean --text "clear unblocked work" --context-file context.jsonl --line
raw: leans ontology, semiotics, epistemology; neglects ethics (least), ...; thin: 2 known words
  | with context (retrieval): leans ontology, praxeology, teleology; ...
  | context moved praxeology +0.57, semiotics -0.39, ...
```

- **Kept in a thread (0.25.0).** `ape-lean --text "..." --store measurements.jsonl --thread
  session-42` also appends the prompt's measurement (no text) to that thread, and the output's
  `stored` field gives its step and the thread's trajectory line so far; `store_trajectory` or
  `MeasurementStore(path).trajectory("session-42")` reads the whole thread.
- **Fast.** Stage 1 only: the bridge loads in about a third of a second and a reading takes
  milliseconds. No graph, database or model.
- **Retrieval first.** The `retrieval` mode adds only context the caller supplies (a list of
  strings or `{text, source, kind}` objects) or a `ContextProvider` returns
  (`StaticContextProvider`, `JsonlContextProvider`, or your own). The prompt is kept whole
  and first.
- **Model rewriting is separate and labelled.** The `model` mode hands prompt and context to
  any command you name (`--expander "<cmd>"`, or `CommandExpander` in Python) that reads stdin
  and writes the expansion. It reads the rewriter as much as the author, so the output names
  the mode, and a failed expansion falls back to retrieval with a note.
- **Raw and expanded, with the shift.** Every expanded reading reports how far the context
  moved each dimension, so you can see what the context, not the author, contributed.
- **Honest floors.** Weights are relative: some dimension is always lowest. Neglected
  dimensions are marked `least` (lowest of the twelve) or `unmatched` (no words for it), and a
  reading on fewer than 8 known words is marked `thin`.

Python:

```python
from advanced_prompting_engine.lean import read_lean
read_lean("clear unblocked work", context=["unblock the release queue"], mode="retrieval")["line"]
```

## Grounds: the words behind each score (0.11.0)

Every face in a lean reading carries its **grounds**: the words of the prompt that pull that
face's score up, strongest first, each with its pull (its share of the face's relevance). A
face with no grounds has nothing in the words arguing for it. The same call works for any
prompt, with no other setup:

```python
from advanced_prompting_engine import read_lean

reading = read_lean("Refactor this Python function so it handles empty input, and add a unit test.", mode="raw")
reading["line"]                                  # the inference: what it leans on, what it leaves out
face = reading["raw"]["leading"][0]
reading["raw"]["faces"][face]                    # the measurement: weight, raw_score, confidence, grounds
# {"weight": ..., "relevance_z": ..., "evidence": "intent", "grounds": [{"word": "...", "pull": ...}, ...],
#  "raw_score": ..., "confidence": ..., "against": [{"word": "...", "pull": -...}, ...],
#  "baseline": ..., "above_baseline": ...}
```

A face's `weight` is its rank within this one prompt: the twelve scores are rescaled so the
strongest is near 1 and the weakest is 0.1, so every prompt has a face near 0.1 and a weight
cannot be compared between prompts. Compare prompts on `raw_score`, the face's relevance before
that rescale (the same measure in every prompt; it can be negative). `confidence` is how sure
the engine is of where the face sits; it is `null` when the face was not placed at all
(`evidence` is `"unmatched"`), and such a face's weight of 0.1 is a default, not a reading.

`raw_score` compares one face across prompts, not two faces within one prompt: each face has a
**baseline** (0.27.0), the raw score it earns from words that say nothing in particular about
it, and the baselines differ. Narrow faces sit below zero (ethics about -0.010, methodology
-0.005) and broad ones above (ontology about +0.007), by the same amount in every prompt. So a
text that never touches ethics still reads ethics lowest on `raw_score`. `above_baseline`
(`raw_score - baseline`) puts the twelve faces on one scale: Kant's "Act only according to that
maxim whereby you can at the same time will that it should become a universal law" ranks ethics
sixth on `raw_score` and first on `above_baseline`. The weights and the leading and neglected
faces do not use it.

Each face also carries its **against** words (0.19.0): the words that pull its relevance down,
strongest first, each with a negative pull. Grounds and against words together sum to the
face's `raw_score`. So one word can pull a face harder than any word pulls any other face while
the rest of the prompt pulls it below the others. When that face lands among the neglected
three, the reading says so in `disagreements`, naming the word, the words against it and where
the face's relevance ranks:

```python
from advanced_prompting_engine import read_lean

reading = read_lean("we owe the data pipeline schema tests and a benchmark", mode="raw")
reading["raw"]["disagreements"][0]["why"]
# "'owe' pulls ethics harder than any word pulls any face, but ... pull it down: its relevance ranks 11 of 12"
```

The `read_lean` MCP tool and the `ape-lean` command return the same grounds, against words and
disagreements.

## Drift: how far writing has moved from its brief (0.13.0)

`read_drift(brief, writing)` reads both texts and compares their raw face scores. `fit` is the
correlation of the two twelve-face profiles (1 when the writing reaches for the dimensions in the
same proportions as the brief, 0 when unrelated); `drift` is `(1 - fit) / 2`, from 0 to 1.
`dropped` names the brief's leading dimensions that the writing ranks in its lower half, `added`
the writing's leading dimensions that the brief ranks in its lower half.

```python
from advanced_prompting_engine import read_drift

brief = "Write a short guide for new nurses on when it is right to refuse an order from a doctor."
result = read_drift(brief, "Install the package, run the build script, then fix any failing test.")
result["line"]      # "drift 0.xx from the brief (fit ...); dropped ...; added ..."
result["faces"]["ethics"]   # {"brief": ..., "writing": ..., "delta": ..., "brief_rank": ..., "writing_rank": ...}
```

On a sample of real prompts, a prompt and the next one in the same conversation drifted about
0.15 on average and two prompts from different conversations about 0.24; a drift reading tells the
two apart about 7 times in 10. Short texts carry few words, so read `thin` before trusting a number.

From the command line, `ape-drift` gives the same reading, and two named checks for a caller that
has to decide: `--min-fit F` passes when `fit >= F`, `--max-drift D` when `drift <= D`.

```text
ape-drift --brief-file brief.md --writing-file draft.md --max-drift 0.2 --line
echo '{"brief": "...", "writing": "...", "min_fit": 0.4}' | ape-drift
```

It exits 0 when the checks pass, 1 when one fails, 2 on bad input and 3 when a text has no known
words (no reading, so the check is neither passed nor failed). Pick limits from your own texts: in
the sample above a prompt and its next one drifted 0.15 on average, so one fixed limit will not
suit every kind of writing.

## Readout: lean, focus and missing foundations (0.14.0)

`read_readout(prompt)` gives a short readout from one reading. `lean` names the leading faces
with each one's stance on its two axes (toward a pole, slightly toward it, or centre), `focus`
the faces that stand out, `control` the structural, bias and mixed shares, and `missing` the
foundations the prompt leaves out: `unplaced` when the engine found no words for a face,
`low` when it placed the face but read it well under the rest.

```python
from advanced_prompting_engine import read_readout

r = read_readout("Refactor this function to remove the duplicated parsing, then add a unit test.")
r["line"]        # "leans ontology (...), ...; focused on ...; structural control 0.xx; missing ..."
r["lean"][0]     # {"face", "weight", "relevance_z", "stance": {"x": {...}, "y": {...}}}
r["missing"]     # [{"face": ..., "why": "unplaced" | "low", "relevance_z": ...}]
```

Every part names the value it comes from in `r["reading"]`, the lean reading it was built on.
Most prompts sit near the centre of each axis, so a stance is usually "slightly" one way.

## Parts: purpose, fallback and next step, apart from the subject (0.24.0)

The twelve faces read what a text is about. Whether a request says what it is for, and what
happens if its condition fails or it gets no answer, are acts, not subjects: a text about
anything can perform them or leave them out, and the faces cannot tell. `read_parts(text)`
reads the two acts from their grammatical markers alone. `purpose` is the final cause: a
purpose clause ("so that", "in order to", "so we can"), a causal "because", or a named end
("the goal is", a "Why:" line). `fallback` is the contingent default: a negative condition
("if not", "if the server is down", "unless told otherwise"), an alternative ("otherwise",
"failing that"), a stated default ("By default, ...", "my default is"), or a statement that no
answer is needed. An exception ("unless critical") and a setting's described default ("off by
default") are not fallbacks and are not counted.

```python
from advanced_prompting_engine import read_parts

r = read_parts("Approve the release so we can ship. If no answer by noon, I will hold it.")
r["line"]                  # 'purpose: stated ("so we can"); fallback: stated ("If no")'
r["fallback"]["markers"]   # [{"marker": "negative condition", "phrase": "If no", "at": 36}]
```

The markers are English and lexical, so a fallback written without one of them ("leave it on
hold for now") is missed; each marker found is listed with its offset, so a caller can check the call.

On 60 hand-labelled prompts from real use (labelled before either reader ran), `purpose`
agreed with the labels on 52 of 60 with no false positives, where the teleology face above its
mean agreed on 22. It finds about half of the stated purposes: a reason given in a plain
sentence ("I'm going to bed, so act like me") is often missed. `fallback` is experimental. On
70 held-out paragraphs of written instructions, 20 of which state a fallback (labelled before
any reader ran; the markers were tuned on a separate 70), it agrees on 54 of 70 and 5 of the 6
fallbacks it reports are real, but it finds only 5 of the 20 (0.26.3, up from 3: it now also reads
a required failure behaviour such as "a build that fails is refused" or "an error message instead
of a blank chart"). Most of the fallbacks it misses are written as a fixed ending form a reader
is told to finish with, which is a house convention rather than English grammar.

On requests for a decision (0.26.4), it reads "the merge waits for your answer", "nothing needs
you" and "until it is made, every run ends red" as fallbacks, and no longer counts an option
labelled "safe: nothing changes". It agrees with hand labels on 27 of 30 development requests
but on only 9 of 19 held-out ones: those labels also count a report's own next step as what
happens without an answer.

`next_step` (0.29.0) reads that act: the text commits its writer, or the work itself, to a
course that goes on without the reader. The markers are a first-person or impersonal future
("I will confirm at six", "the site will go down when the tests finish"), a course under way
("the build is running now"), a scheduled one ("Tomorrow: deploy the fix") and a queued one
("filed for repair"). A step that waits on the reader ("if you agree, I will merge"), a
question, a quotation, an answer option and a refusal are not next steps.

```python
from advanced_prompting_engine import read_parts

r = read_parts("Both fixes are merged. I will confirm the figures at six.")
r["next_step"]["stated"]   # True
r["fallback"]["stated"]    # False: nothing here depends on failure or silence
```

To ask whether a text says what happens without an answer, take either part. 0.32.1 also reads what
follows from leaving something alone ("doing nothing keeps the old price"), a state that lasts
until an event, and a plain "nothing to answer"; it no longer counts words inside a quotation or an
offered answer. On 80 held-out reports and requests, labelled before the frozen markers were scored on
them, it agrees with the labels on 58 (0.32.0: 55, a difference that chance can explain); it misses 17
of the 52 that say so and reports 5 of the 28 that do not. An earlier, smaller set gave 31 of 40, which
was too favourable. What it misses is mostly a next step told in plain words without a marker ("the
upload follows by itself"). It is experimental.

`audience` (0.30.0) reads whether the text says who the piece it asks for is for: a named
audience ("aimed at beginners"), a piece made for or addressed to someone ("a summary for the
board", "a letter to my landlord", "a children's story"), or what the reader is like, knows or can
do with it ("like I am five", "I am new to physics", "so that new staff can follow it"). People who
are only the subject of a text are not its audience.

```python
from advanced_prompting_engine import read_parts

r = read_parts("Write a summary of the outage for the board.")
r["audience"]["stated"]    # True
r["audience"]["markers"][0]   # {"marker": "made for readers", "phrase": "Write a summary of the outage for the board", "at": 0}
read_parts("Why do teenagers sleep late?")["audience"]["stated"]   # False: they are the subject
```

On 200 held-out first prompts from the public OpenAssistant (oasst1) set, labelled before the
frozen markers were scored on them, 25 of which state an audience, it finds 14 of the 25 and
reports 4 that are not there: a balanced accuracy of 0.77, against 0.59 for the hermeneutics face
above its mean. It is experimental: an unmarked audience is often missed, so `stated: false` means
"no marker found".

`limits` (0.31.0) reads whether the text sets a bound that the answer must stay inside: an amount
("in 200 words", "give me five ideas"), a form ("as a table", "step by step"), an exclusion ("do not
use jargon") or a requirement ("it must rhyme"). A number, a "must" or a "do not" that belongs to the
subject is not a limit.

```python
from advanced_prompting_engine import read_parts

r = read_parts("Explain tides in 200 words. Do not use jargon.")
[m["marker"] for m in r["limits"]["markers"]]   # ["amount", "exclusion"]
read_parts("Why do cats not like water?")["limits"]["stated"]   # False: it belongs to the subject
```

On 160 held-out first prompts drawn at random from the same public set, labelled before the frozen
markers were scored on them, 48 of which set a limit, it finds 23 of the 48 and reports 6 that are
not there: a balanced accuracy of 0.71, against 0.53 for the hermeneutics face above its mean. It is
experimental: about half of the limits are missed, so `stated: false` means "no marker found", and a
form that is the subject ("center an element in an HTML table") is still read as a limit.

`context` (0.32.0) reads whether the text supplies something that the answer is to work from: the
writer's situation ("I have two dogs", "my code fails with error 404"), material ("this list: ...",
pasted text, code) or a statement about the case laid down beside the request. A bare question, a
wish that restates the request ("I want to learn French"), a role for the assistant and the contents
of an invented piece ("Write a story. The hero is a baker.") are not context.

```python
from advanced_prompting_engine import read_parts

r = read_parts("I have two dogs. The flat is small. Which breed should I add?")
[m["marker"] for m in r["context"]["markers"]]   # ["situation", "background"]
read_parts("How do I sort a list in Python?")["context"]["stated"]   # False: a bare question
```

On 200 held-out first prompts drawn at random from the public OpenAssistant oasst2 set, none of them
in oasst1, labelled before the frozen markers were scored on them, 44 of which supply context, it
finds 25 of the 44 and reports 10 that are not there: a balanced accuracy of 0.75, against 0.57 for
the teleology face above its mean (the best face on the development set). The labels come from one
reader, so their own error is not known. It is experimental: `stated: false` means "no marker found".

## Trajectory: measuring a thread of prompts (0.15.0)

`read_trajectory(texts)` reads a list of texts in the order they were written (one
conversation, or a document's drafts) on their raw face scores. `signature` is the mean raw
score of each face over the readable texts; each step carries `drift_from_previous` and
`drift_from_signature` (the same measure as `read_drift`, against the thread before it, or its
last `window` texts); `trend` is each face's slope per step, and `rising` and `falling` name
the faces moving most. `MeasurementStore(path)` keeps each text's measurement in a JSON Lines
file, grouped by thread, without the text itself (only its sha256 and length), so a thread can
be measured as it grows.

```python
from advanced_prompting_engine import MeasurementStore, read_trajectory

t = read_trajectory([
    "What does a doctor owe a patient who refuses treatment?",
    "Is it ever right to override that choice to protect the patient?",
    "Install the package, run the build script, then fix any failing test.",
])
t["signature_leading"]                   # what the thread as a whole reaches for
t["steps"][2]["drift_from_signature"]    # how far the last prompt moved from the thread

import tempfile, pathlib
store = MeasurementStore(pathlib.Path(tempfile.mkdtemp()) / "measurements.jsonl")
store.add("What does a doctor owe a patient who refuses treatment?", thread="ethics-chat")
store.trajectory("ethics-chat")["readable"]
```

On 321 steps of real prompt conversations, a conversation's running signature tells its next prompt from
another conversation's prompt a little better than the previous prompt alone does (AUC 0.586 against 0.541).

## Example: Natural Language Intent

The same basis the `create_prompt_basis` MCP tool returns is a plain Python call (0.18.0), with no
server to start: it builds the canonical graph in memory once per process (about a second) and
reads the shipped graph only (constructs added with `extend_schema` live in the server's database).

```python
from advanced_prompting_engine import create_prompt_basis

basis = create_prompt_basis(intent="Design an ethical framework for autonomous vehicle decision-making")
basis["coordinate"]["ethics"]                    # x, y, weight, grounds, raw_score, ... for each of the 12 faces
basis["coordinate"]["ethics"]["raw_score"]       # relevance before the within-prompt rescale (0.20.0)
basis["coordinate"]["ethics"]["above_baseline"]  # raw_score less the face's baseline, as read_lean (0.28.0)
focused = create_prompt_basis(intent="Design an ethical framework for autonomous vehicles", focused=True)
focused["top_faces"][0]["face"]                  # the guidance-centric reading
```

The engine locates this intent across all 12 philosophical dimensions and returns:

```json
{
  "coordinate": {
    "epistemology":  {"x": 4, "y": 4, "weight": 0.76},
    "ontology":      {"x": 6, "y": 5, "weight": 0.73},
    "praxeology":    {"x": 7, "y": 4, "weight": 0.72},
    "heuristics":    {"x": 5, "y": 3, "weight": 0.66},
    "phenomenology": {"x": 7, "y": 4, "weight": 0.61},
    "ethics":        {"x": 6, "y": 4, "weight": 0.53},
    "...": "...all 12 faces with (x,y) position and relevance weight"
  },
  "harmonization": [
    {"pair": ["ontology", "praxeology"], "resonance": 0.15},
    {"pair": ["axiology", "ethics"],     "resonance": 0.05},
    "...6 complementary pairs with resonance scores"
  ],
  "spokes": {
    "ontology":      {"classification": "weakly_integrated", "strength": 0.042},
    "epistemology":  {"classification": "weakly_integrated", "strength": 0.039},
    "...": "...per-face behavioral signatures"
  },
  "central_gem": {"coherence": 0.69, "classification": "highly_coherent"},
  "construction_questions": {
    "ethics": {
      "template": "What moral obligations does this prompt impose or assume?",
      "position_summary": "balanced Deontological/Consequential + moderately Agent-focused",
      "meaning_mechanism": "composition",
      "phase": "evaluation"
    },
    "...": "...12 position-specific philosophical questions to guide prompt construction"
  }
}
```

The output tells you: within this intent, knowledge validation (epistemology 0.76) ranks first, then what entities exist (ontology 0.73) and action structure (praxeology 0.72). Ethics ranks lower (0.53): present, but not what this wording leads with. These weights are ranks within this one intent (see [What the numbers mean](#what-the-numbers-mean)). The harmonization shows ontology and praxeology resonate strongly (0.15) — the theoretical "what exists" aligns with the practical "how to act."

## Example: Pre-formed Coordinate

For precise control, pass a coordinate (to the MCP tool, or to the Python call) instead of an intent:

```text
coordinate = {
    "ontology": {"x": 0, "y": 0, "weight": 1.0},      # corner: particular + static
    "ethics": {"x": 0, "y": 11, "weight": 0.9},         # corner: deontological + act
    "methodology": {"x": 0, "y": 0, "weight": 0.8},     # corner: analytic + deductive
    # ...all 12 faces with x (0-11), y (0-11), weight (0-1)
}
result = create_prompt_basis(coordinate=coordinate)
```

## Architecture

- **Stack:** Python + NetworkX (topology) + numpy (computation) + SQLite (persistence) + MCP SDK
- **Graph:** 1873 nodes, 2279 edges (12 faces × 144 constructs + 132 nexi + 1 central gem)
- **Pipeline:** 8 stages (Intent Parser → Coordinate Resolver → Position Computer → Construct Resolver → Tension Analyzer → Nexus/Gem Analyzer → Spoke Analyzer → Construction Bridge)
- **Geometry:** Vector Equilibrium (cuboctahedron) as latent inter-face topology, cube model for 6 complementary pairs
- **Deployment:** an MCP server over stdio, or one shared copy per machine as a Claude Code plugin (below); numpy is the only extra runtime dependency beyond the MCP SDK and NetworkX

## Documentation

- `docs/DESIGN.md` — Full design specification
- `docs/CONSTRUCT-v2.md` — The Construct specification (what faces, points, spectrums, nexi, gems, spokes ARE)
- `docs/CONSTRUCT-v2-questions.md` — 144 construction question templates by zone
- `docs/adr/` — 13 Architecture Decision Records

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Rebuilding the semantic bridge (optional)

The shipped package includes pre-computed BGE-derived artifacts (`semantic_bridge.npz`, `semantic_vocab.json`). To rebuild them from scratch (e.g., after pole-synonym edits), install the build extras:

```bash
pip install -e ".[build]"
python -m nltk.downloader wordnet omw-1.4
python scripts/build_semantic_bridge.py
```

The build uses BAAI/bge-large-en-v1.5 (~1.3 GB, downloaded once to HuggingFace cache) and `wordfreq` for frequency ordering. Runtime dependencies are unaffected — end users only receive the pre-computed artifacts.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

## Security

See [SECURITY.md](SECURITY.md) for vulnerability reporting instructions.

## License

MIT

## How this plugin runs its MCP server (shared background service)

Claude Code normally starts a private copy of a plugin's MCP server for every open session. This
plugin instead runs **one shared copy per machine**: its MCP entry launches `shared_mcp.py connect`,
which on first use creates a small Python environment under `~/.local/state/shared-mcp/`, registers a
login-time background service (launchd on macOS, `systemd --user` on Linux, a detached process
elsewhere) that runs the server once and serves it to every session over HTTP on `127.0.0.1` only,
and then connects. Later sessions just connect. The first run prints a one-line notice.

If a background service cannot be set up (no network, no service manager, an unusual OS), the
original server runs directly as before — never a broken plugin. To opt out permanently set
`SHARED_MCP_DISABLE=1` in your environment; to remove the service run
`python3 <plugin>/shared_mcp.py stop --name advanced-prompting-engine`. State, logs and the service definition live under
`~/.local/state/shared-mcp/advanced-prompting-engine/`. The kit is the single file `shared_mcp.py` vendored into this plugin; source, tests and design notes: https://github.com/JoshuaRamirez/shared-mcp
