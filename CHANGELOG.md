# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.32.2] - 2027-01-01

### Fixed

- `read_parts` no longer stalls on a long run of blank space. Patterns that look for the start of a
  line tried every blank character of the run anew, so 20,000 spaces took 14 seconds and 2,000 blank
  lines took more than two minutes, which also held up every other caller of the same server. A run of
  nine or more blank characters is now shortened before matching, and each marker's phrase and offset are
  still those of the text as given. Readings are unchanged.

## [0.32.1] - 2027-01-01

### Fixed

- `read_parts` reads more of what a text says will happen without an answer. `fallback` now counts the
  effect of leaving something alone ("doing nothing keeps the old price", "if you skip it, ..."), a
  state that lasts until an event ("the leak remains until the crew comes"), "on hold", and "nothing is
  asked of you", "nothing to answer" and "for your information". `next_step` now counts work that the
  writer has under way ("I'm having it checked now"), a labelled next step ("Next session: ...") and a
  fault that has its own ticket. A paragraph that opens with "Yes, ..." is no longer taken for an
  offered answer as a whole.
- `fallback` no longer counts words inside a quotation or an offered answer ("grey: leave it grey until
  you decide [free, but dull]"), nor "stays as it is in either case". `next_step` no longer counts a
  bold question ("**Should I run it once the office is open?**").
- The README's figure for this reading is corrected. On 80 new held-out texts, labelled before the
  frozen markers were scored on them, it agrees with the labels on 58, against 55 for 0.32.0. The
  earlier figure, 31 of 40, was too favourable. The two parts stay experimental.

## [0.32.0] - 2026-12-30

### Added

- `read_parts` reads a sixth act, `context`: the text supplies something that the answer is to work
  from. The markers are the writer's situation ("I have two dogs", "my code fails with error 404"),
  material ("this list: ...", pasted text, code) and a statement about the case laid down beside
  the request ("The library is closed on Sundays. When ..."). A bare question, a wish that restates
  the request, a role for the assistant and the contents of an invented piece are not context.
  `line` names it only when it is stated. On 200 held-out prompts drawn at random from the public
  oasst2 set, none of them in oasst1, labelled before the frozen markers were scored on them, 44 of
  which supply context, it finds 25 and reports 10 that are not there: balanced accuracy 0.75,
  against 0.57 for the teleology face. The labels come from one reader. The part is experimental.

## [0.31.0] - 2026-12-30

### Added

- `read_parts` reads a fifth act, `limits`: the text sets a bound that the answer, or the piece it
  asks for, must stay inside. The markers are an amount ("in 200 words", "give me five ideas"), a
  form ("as a table", "step by step"), an exclusion ("do not use jargon") and a requirement ("it
  must rhyme", "make sure that every line ends in a question"). A number, a "must" or a "do not"
  that belongs to the subject is not a limit. `line` names it only when it is stated. On 160
  held-out prompts drawn at random from the public oasst1 set, labelled before the frozen markers
  were scored on them, 48 of which set a limit, it finds 23 and reports 6 that are not there:
  balanced accuracy 0.71, against 0.53 for the hermeneutics face. The part is experimental. Known
  fault: a form that is the subject ("center an element in an HTML table") is read as a limit.

## [0.30.0] - 2026-12-29

### Added

- `read_parts` reads a fourth act, `audience`: the text says who the piece it asks for is for. The
  markers are a named audience ("aimed at beginners"), a piece made for or addressed to someone
  ("a summary for the board", "a letter to my landlord"), what the reader is like or knows ("like
  I am five", "I am new to physics") and what the reader can do with it. People who are only the
  subject, and the users of something that is not read, heard or shown, are not an audience.
  `line` names it only when it is stated. On 200 held-out prompts from the public oasst1 set,
  labelled before the frozen markers were scored on them, balanced accuracy is 0.77 (14 of 25
  found, 4 false), against 0.59 for the hermeneutics face. The part is experimental.

## [0.29.0] - 2026-12-29

### Added

- `read_parts` reads a third act, `next_step`: the text commits its writer, or the work itself,
  to a course that goes on without the reader ("I will confirm at six", "the build is running
  now", "Tomorrow: deploy the fix", "filed for repair"). A step that waits on the reader ("if
  you agree, I will merge"), one inside a question, a quotation or an answer option, and a
  refusal are not next steps. `line` names it only when it is stated. A fallback says what
  happens when something fails or is absent; a next step says what happens anyway, so a reader
  who asks "what happens if I do not answer?" is served by either. On 40 held-out reports and
  requests, labelled by a separate reader before any marker ran, fallback or next step agrees
  with the labels on 31, against 23 for 0.28.0's fallback alone. The part is experimental: a
  first version of the markers did not improve on an earlier held-out set (26 of 40 before and
  after), which then became development data.

### Fixed

- A fallback marker inside the bracketed note of an answer option ("keep it [safe: nothing
  changes]") is not counted, nor is the adverb "otherwise" in "the evidence says otherwise" or
  "an otherwise sound plan".

## [0.28.0] - 2026-12-19

### Added

- Each face of `create_prompt_basis`'s coordinate, of its compact coordinate and of its focused
  `top_faces` carries `baseline` and `above_baseline`, the same numbers `read_lean` gives since
  0.27.0. A basis caller can now compare the twelve faces within one prompt on one scale
  instead of on `raw_score`, where the faces' fixed offsets decide the lowest face. Both are
  null for a pre-formed coordinate (no text, so no raw score) and on the cloud embedding path,
  whose scores the local baseline does not describe. Weights and every other basis field are
  unchanged.

## [0.27.0] - 2026-12-19

### Added

- Each face of a lean reading (`read_lean`, `read_text`) carries `baseline` and
  `above_baseline`. The baseline is the raw score a face earns from words that say nothing in
  particular about it: the squared-IDF weighted mean of the face's discriminative similarity
  over the vocabulary (`GeometricBridge.face_baseline()`), the same in every prompt. The
  baselines differ by face because the face centroids differ in breadth: ethics about -0.010,
  methodology -0.005, ontology +0.007. So `raw_score` compares one face across prompts, but
  not two faces within one prompt; `above_baseline` (`raw_score - baseline`) does. On 2,705
  readings of real prompts, ethics sat in the lowest tenth of all raw scores in 73% of them
  and in 15% above its baseline; Kant's categorical imperative ranks ethics sixth on raw score
  and first above its baseline. Weights, the leading and neglected faces, and the one-line
  lean are unchanged.

### Fixed

- The comment on the bridge's partial per-face column centering said "0.5"; the code
  subtracts 0.2 of each face's vocabulary mean, as 0.7.0 recorded. The comment now gives the
  benchmark scores behind that choice.

## [0.26.4] - 2026-12-18

### Fixed

- `read_parts` reads whether a request for a decision says what happens without an answer.
  It now reads something left waiting on the reader's word ("the merge waits for your
  answer"), a statement that nothing is needed ("nothing needs you", "it needs nothing from
  you", "nothing for you to do"), the state that holds until the act is done ("Until it is
  made, every nightly run ends red") and "stays on hold". "Nothing changes" no longer counts
  after a colon, where it labels an option's effect ("safe: nothing changes"), and "changes
  nothing" no longer counts at all: it says an action is harmless, not what happens without
  an answer. On 30 requests for a decision labelled before any reader ran (the development
  set), agreement rose from 20 to 27 of 30 and false positives fell from 7 to 1; on 19
  separately labelled requests, scored once, from 7 to 9 of 19. On the 70 development
  paragraphs of written instructions agreement is unchanged (63 of 70). `fallback` stays
  experimental.

## [0.26.3] - 2026-12-18

### Changed

- `read_parts` finds more fallbacks in written instructions. Besides marked clauses, it now
  reads a required failure behaviour ("a build that fails the check is refused", "any other
  failure stops the run", "a script that refuses is a stop", "an error message instead of a
  blank chart", "even on failure"), a request to report what could not be done ("say anything
  you could not test and why"), and a condition on something going wrong ("if anything goes
  wrong", "if the test checks something wrong"). Failures named as the subject ("show the
  refusals stop") are not counted. On the same 70 held-out paragraphs as 0.26.2 (the markers
  were changed against the separate 70 only, and the held-out set was scored once),
  agreement rose from 52 to 54 of 70 and recall from 3 to 5 of 20, with false positives
  unchanged at 1. On 1,029 general prompts the number of texts read as stating a fallback is
  unchanged (5). `fallback` stays experimental.

## [0.26.2] - 2026-12-17

### Fixed

- `read_parts` reads a fallback with fewer false positives. A negative condition now counts
  whatever its subject ("if the server is down", "if the language lacks a rule"), not only
  after a pronoun. "unless" counts only before someone's word or decision ("unless told
  otherwise", "unless she names another"), not as a plain exception ("unless critical").
  "by default" counts only where it opens a clause ("By default, I will ..."), not where it
  describes a setting ("off by default"). On 70 held-out paragraphs of written instructions,
  20 with a fallback (labelled by meaning before any reader ran; the markers were changed
  against a separate 70), agreement rose from 45 to 52 of 70 and false positives fell from 8
  to 1; recall stayed at 3 of 20, so `fallback` stays experimental. `purpose` is unchanged.

## [0.26.1] - 2026-12-17

### Changed

- `MeasurementStore` keeps an index beside its file (`<file>.index.json`): how many
  bytes of the file it covers and the byte offset of each thread's records. Adding a
  text and reading one thread (`add`, `records(thread)`, `trajectory`, `threads`) no
  longer read the whole file, only the lines added since the index was saved and the
  thread's own lines. `ape-lean --store` on a 13,000-record store (10 MB) took a median
  0.200 s and now 0.094 s, near its 0.08 s on an empty store; its output is unchanged.
  The index is a cache: missing, unreadable or not matching the file, it is rebuilt
  from the file; lines another writer appended are indexed on the next call; a folder
  that cannot be written leaves the store working without it. It grows by about ten
  bytes per record.

## [0.26.0] - 2026-12-17

### Changed — axis confidence is measured from each axis's neutral point
- A face's axis confidence (local reader) was the distance of the text's mean axis
  projection from 0.5. Each axis's vocabulary sits off 0.5 by its own amount (0.34 to
  0.66), so an axis far off 0.5 read as confident for almost any text and an axis near
  it rarely did. Whether a low-relevance face was left unplaced therefore depended on
  the face's vocabulary, not on the text: methodology, whose axes sit near 0.5, was
  unplaced in 47% of 1,497 sampled working prompts, while ethics and aesthetics, below
  the relevance cut even more often, were almost never unplaced.
- Confidence is now measured from each axis's neutral point, the IDF-weighted mean
  projection of the whole vocabulary (`GeometricBridge._neutral_axis_centre`), scaled so
  that a pole is 1. These confidences run lower, so the local unplaced threshold is
  `LOCAL_CONFIDENCE_THRESHOLD = 0.02` (the cloud path, already calibrated per axis,
  keeps 0.05). On 1,025 general prompts the unplaced faces per prompt go from 0.26 to
  0.24, and the most-unplaced face from 11.1% (methodology) to 6.4% (aesthetics); on
  1,497 working prompts, from 0.58 to 0.38 per prompt, methodology 47.4% to 7.6%.
  A face now goes unplaced when the text does not move its axes, whichever face it is:
  on the working prompts aesthetics rises from 0.1% to 26%.
- Weights change slightly (they carry `0.7 + 0.3 * confidence`); positions do not.

## [0.25.0] - 2026-12-17

### Added — `ape-lean` keeps each reading in a thread
- `ape-lean --store <file> --thread <name>` appends the prompt's measurement (raw face
  scores and confidences, its sha256 and length; never the text) to that thread of a
  measurement store, as the `store_measure` MCP tool does, and adds
  `"stored": {"thread", "step", "steps", "line"}` to the JSON output. A command-line
  caller that already reads each prompt (a hook, a script) can now keep a conversation's
  trajectory in the same call, without sending every earlier text again; the shared
  store is the one `store_trajectory` reads. `--line` output is unchanged.
- A blank `--thread` exits 2. A store that cannot be written does not lose the reading:
  `stored` then carries `{"status": "error", "message"}` and the exit code stays 0.

## [0.24.0] - 2026-12-16

### Added — purpose and fallback, read apart from a text's subject
- `read_parts(text)` (plain call and MCP tool): whether a text states its purpose and its
  fallback, read from grammatical markers alone, so its subject cannot move the answer.
  `purpose` is a purpose clause ("so that", "in order to", "so we can"), a causal "because"
  or a named end ("the goal is", a "Why:" line); `fallback` is a negative condition ("if
  not", "unless"), an alternative ("otherwise"), a stated or waiting default, the status quo,
  or a statement that no answer is needed. Each part lists the markers found with their
  offsets. The face reading is not used and is unchanged.
- Measured on 60 hand-labelled prompts from real use, labelled before either reader ran and
  not used to choose the markers: `purpose` agrees with the labels on 52 of 60 (balanced
  accuracy 0.73; no false positives, 7 of 15 stated purposes found), where the teleology face
  above its mean agrees on 22 of 60 (0.47, chance). `fallback` could not be measured there
  (one prompt in 60 states one) and agreed on 9 of 20 hand-labelled requests elsewhere, below
  the face rule's 12: treat it as experimental.

## [0.23.0] - 2026-12-15

### Added — the words against a face in the construction basis
- Every face of `create_prompt_basis`'s `coordinate` carries `against`: the prompt words that
  pull its relevance down, strongest first, each with a negative `pull`, the same list
  `read_lean` gives since 0.19.0. With `grounds` beside it, a face's relevance can be read
  both ways from the basis: what pulled it up and what held it down.
- The `compact` coordinate and the `focused` top faces carry `against` as a list of words, as
  they do `grounds`.
- A pre-formed coordinate and a cloud-embedded prompt have no per-word pulls, so their faces
  carry `against: []`. Weights, raw scores and grounds are unchanged.

## [0.22.0] - 2026-12-15

### Added — the measurement store through the MCP server

- `store_measure(text, thread="default")` MCP tool: measures one prompt and keeps its
  record (raw face scores, confidences, sha256 and length; never the text) in a thread
  of the server's measurement store. Returns the record, the thread's length and its
  trajectory line so far.
- `store_trajectory(thread=None, window=None)` MCP tool: a kept thread's trajectory,
  the same as `read_trajectory` on the same texts, without re-reading them; with no
  thread, the threads in the store and their number of steps.
- The store is `measurements.jsonl` beside the server's database
  (`~/.advanced-prompting-engine/` by default), or the path in
  `$APE_MEASUREMENT_STORE`, or `create_server(measurement_path=...)`.
  `server.measurement_store_path()` says which.

## [0.21.0] - 2026-12-15

### Added — pluggable optional cloud embeddings (ADR-015)
- Pluggable embedding providers in `advanced_prompting_engine.providers` (`LocalEmbeddingProvider`
  by default, plus `OpenAIEmbeddingProvider` and `GeminiEmbeddingProvider`) configured from
  explicit process environment variables (`APE_EMBEDDING_PROVIDER`, model, dimension, and timeout).
- Optional package extras `advanced-prompting-engine[openai]` and `advanced-prompting-engine[gemini]`
  with lazy imports: the default offline path needs no API keys and no new dependencies, and
  selecting a cloud provider without its extra raises an explicit `ImportError` naming the extra.
- `CloudSemanticBridge` (`advanced_prompting_engine.math.cloud_bridge`) projects normalized cloud
  vectors onto the 12 faces, 24 calibrated axes, and 3 phases, supporting model-matched `.npz`
  archives or lazy first-request provider calibration (`ensure_loaded_for_provider`) with
  process-lifetime failure memoization, plus `scripts/build_cloud_anchors.py`.
- `IntentParser` and `PipelineRunner` support optional cloud embeddings with graceful fallback to
  the local BGE `GeometricBridge` on missing credentials, timeouts, or API errors, populate
  `raw_score` from the cloud bridge's relevance (with empty `grounds`) on the cloud path, and
  preserve the spread-relative relevance cut and phase floor shift.

## [0.20.0] - 2026-12-15

### Added — raw scores and confidence in the construction basis
- Every face of `create_prompt_basis`'s `coordinate` carries `raw_score`: the face's relevance
  before the within-prompt rescale, the same number `read_lean` gives since 0.12.0. The weights
  are ranks within one prompt; `raw_score` is what compares faces between prompts. A pre-formed
  coordinate has no words, so its faces carry `raw_score: null`.
- The `compact` coordinate and the `focused` top faces carry `raw_score` and `confidence` as
  `read_lean` gives them: confidence rounded to three places, and `null` for a face the engine
  could not place (it sits at the grid centre by default). Before, neither form said which faces
  were placed.
- The full coordinate keeps its numeric `confidence` (0.0 for an unplaced face) and its `source`,
  so existing callers read it as before.
- The compact form grows by about 500 bytes (median 7,808 to 8,317 on 200 sample prompts).
  Its size test's cap goes from 8,000 to 9,000 bytes; it is still more than five times smaller
  than the full basis.

## [0.19.0] - 2026-12-14

### Added — the words against a face, and a flag when the strongest pull ranks least
- Every face of a lean reading carries `against`: the words that pull its relevance down,
  strongest first, each with a negative pull (`GeometricBridge.face_against`). A face's grounds
  and against words together sum to its `raw_score`.
- A lean reading carries `disagreements`: when the face that holds the strongest single word
  pull of the reading is among the neglected three, it names that face, the word, its pull, the
  face's relevance rank and the words against it, with a one-line `why`. Before, such a reading
  showed a strong ground on a face ranked least with nothing to explain it. The cause is not the
  rescale or the axis confidence: one word's pull is only part of a face's relevance, and the
  other words can pull it below the rest. Weights, leading and neglected faces are unchanged.

## [0.18.0] - 2026-12-14

### Added — the construction basis as a plain Python call
- `from advanced_prompting_engine import create_prompt_basis` runs the same eight stages as the
  `create_prompt_basis` MCP tool and returns the same construction basis as a dict, with
  `intent` or `coordinate` and the `compact` and `focused` modes, without starting the server
  or importing the MCP SDK. Bad input raises `ValueError` where the tool returns an error
  status. It builds the canonical graph in memory once per process and reads the shipped graph
  only: constructs added with `extend_schema` live in the server's database.
- The README's natural-language example is now that call, so the README test runs it.

## [0.17.1] - 2026-12-14

### Fixed — the MCP server starts from a fresh install
- `mcp` is now held below 2 (`mcp>=1.0,<2`). mcp 2 renamed `FastMCP` and removed
  `mcp.server.fastmcp`, so a fresh install, which resolved mcp 2.x, could import the package
  but not start the server. CI now imports the server from the built wheel, not only the
  package.

## [0.17.0] - 2026-12-14

### Added — grounds in the construction basis
- `create_prompt_basis` now gives each face of its `coordinate` the same `grounds` as
  `read_lean`: the prompt words that pull the face's relevance up, strongest first, each with
  its `pull`. A client reading the full basis can see why a face scored as it did without a
  second call. A pre-formed coordinate (no words) gets an empty list on every face.
- The compact output's `coordinate` and the focused output's `top_faces` carry the ground
  words alone (no pulls), so they stay small.

## [0.16.0] - 2026-12-14

### Added — `ape-drift`: drift and fit checks from the command line
- A new command, `ape-drift`, gives `read_drift`'s reading to any caller that runs commands
  rather than Python: `--brief`/`--brief-file` and `--writing`/`--writing-file`, or a JSON
  object `{"brief", "writing"}` on stdin; `--line` prints only the one-line reading.
- Two named checks turn the reading into a decision: `--min-fit F` (the writing fits its
  brief when `fit >= F`) and `--max-drift D` (it has not drifted when `drift <= D`); the
  limits may also come as `min_fit` and `max_drift` in the stdin object. The output then
  carries `checks: {name: {limit, value, pass}}`.
- Exit codes a caller can branch on: 0 the reading's checks pass, 1 a check failed, 2 bad
  input, 3 no reading (a text has no known words; the check's `pass` is null, neither passed
  nor failed). No new dependency.

## [0.15.0] - 2026-12-14

### Added — measurement store and the trajectory of a thread of prompts
- `read_trajectory(texts, window=None)` (also `advanced_prompting_engine.lean.read_trajectory`,
  `trajectory_of` for records already made, and the `read_trajectory` MCP tool) reads a list
  of texts in order on their raw face scores: the thread's `signature` (each face's mean raw
  score over its readable texts) and the faces it leads with, each step's
  `drift_from_previous` and `drift_from_signature` (the measure `read_drift` uses, against
  the thread before the step or its last `window` texts), each face's `trend` (slope per
  step), and the faces `rising` and `falling` once three texts are readable. Thin texts are
  listed and left out of the measures.
- `MeasurementStore(path)` keeps each text's measurement (raw scores, confidences, known
  words, sha256 and length; never the text) in a JSON Lines file, grouped by thread, with
  `add`, `records`, `threads` and `trajectory`. No new dependency.
- On 321 steps of real prompt conversations, a conversation's running signature tells its
  next prompt from another conversation's (AUC 0.586) better than the previous prompt alone
  does (0.541). Both are modest: long conversations range over many subjects.
- The README has a trajectory section (its example is run by the tests).

## [0.14.0] - 2026-12-13

### Added — readout: a prompt's lean, its focus, and the foundations it is missing
- `read_readout(prompt)` (also `advanced_prompting_engine.lean.read_readout`, `readout_of` for
  a reading already made, and the `read_readout` MCP tool) gives one short readout from one
  reading: `lean` names the leading faces with each one's stance on its two axes (toward a
  pole, slightly toward it, or centre); `focus` the faces whose relevance stands at least one
  standard deviation over the prompt's mean (focused, moderate, broad or diffuse); `control`
  the structural, bias and mixed shares of the placed faces' weights; `missing` the faces the
  prompt leaves out, `unplaced` (no words for it) apart from `low` (placed, relevance at least
  one standard deviation under the mean). Unplaced faces are never reported as a weight.
- Every lean face carries `position` (`{"x", "y"}` on the 12-point grid; null when unplaced).
- On 1,012 real prompts, the one-line lean names three neglected faces each time; 1,010 of
  those 3,036 were placed and not low. The readout does not call those missing: it names 2.0
  missing faces on average, 265 of them unplaced.
- On those prompts most axis positions sit at 4 to 7 (only 14% in the outer thirds), so the
  readout says "slightly" for positions next to the centre rather than calling them a pole.
- The README has a readout section (its example is run by the tests).

## [0.13.0] - 2026-12-13

### Added — drift: how far writing has moved from its brief
- `read_drift(brief, writing)` (also `advanced_prompting_engine.lean.read_drift` and the
  `read_drift` MCP tool) reads both texts and compares their raw face scores: `fit` is the
  correlation of the two centred twelve-face profiles, `drift` is `(1 - fit) / 2` in [0, 1],
  `dropped` names the brief's leading dimensions the writing ranks in its lower half, and
  `added` the writing's leading dimensions the brief ranks in its lower half. Each face carries
  both raw scores, their difference and both ranks; `thin` warns when either text has few
  known words.
- On 129 pairs of real prompts, a prompt and the next one in the same conversation drift 0.150
  on average and a prompt from another conversation 0.243; drift tells the two apart with an
  AUC of 0.715.
- The README has a drift section (its example is run by the tests).

## [0.12.0] - 2026-12-12

### Added — raw face scores, so prompts can be compared
- Every face of a lean reading (`read_lean`, the `read_lean` MCP tool, `ape-lean`) now carries
  `raw_score`: its relevance before the within-prompt rescale. The `weight` is rescaled per
  prompt to [0.1, 1], so it ranks faces inside one prompt and some face always sits near 0.1;
  `raw_score` is the same measure in every prompt and is the one to compare across prompts.
- Every face also carries `confidence`, the axis-projection confidence its weight was scaled
  by, or `null` when the face was not placed (`evidence: "unmatched"`), so a default 0.1 can be
  told apart from a low reading.
- The README says what the weight is and is not.

## [0.11.2] - 2026-12-12

### Added — one version, held equal
- `scripts/bump_version.py`: prints the version in each place it is written
  (`pyproject.toml`, `.claude-plugin/plugin.json`, the package `__init__.py`, and the newest
  `CHANGELOG.md` entry), `--check` exits 1 naming any place that differs, and
  `bump_version.py X.Y.Z` sets all three files together and adds the changelog heading.
- `make version` and `make bump VERSION=X.Y.Z` run it.
- `tests/test_version.py`: every place agrees, the imported package and a reading's `engine`
  field report the written version, and the script moves all places together on a copy.

## [0.11.1] - 2026-12-12

### Changed — the README says what the engine is for
- The README, package description, plugin description, MCP server instructions and design
  document now describe the engine as a general-purpose prompt inference and philosophically
  grounded measurement engine, for generating and inferring prompts in any setting: inference
  (`read_lean`), measurement with grounds, and generation (`create_prompt_basis`).
- New README section "What the numbers mean": face weights are ranks within one prompt (the
  within-prompt rescale), low-confidence faces are unplaced, grounds say why, the 24 axis
  positions carry stance, and what the engine does not measure (pace, topic).
- The worked example reads its weights as ranks, not amounts; the coordinate example is marked
  as an MCP call (there is no plain Python `create_prompt_basis` yet); the deployment line
  names the shared-server mode.

### Added
- `tests/test_readme.py`: every Python example in the README runs as written, and the README
  keeps its statement of purpose and of what the weights mean.

## [0.11.0] - 2026-12-12

### Added — grounds for every score
- Each face of a lean reading carries `grounds`: the prompt words that pull its relevance up,
  strongest first, each with its `pull` (its share of the face's relevance; a face's pulls add
  up to its relevance). Returned by `read_lean` in Python, the `read_lean` MCP tool and
  `ape-lean`. A face with no grounds has no words arguing for it.
- `GeometricBridge.face_grounds(tokens, top_k=3)`.
- `from advanced_prompting_engine import read_lean`: the plain top-level call (lazy, so importing
  the package does not load the reader).

### Changed
- `GeometricBridge.face_relevance` now builds its rows through `_token_rows`, shared with
  `face_grounds`; the scores are unchanged.

## [0.10.0] - 2026-12-11

### Added — leans with just-in-time context expansion
- `advanced_prompting_engine.lean`: `read_lean(prompt, context, mode)` reads which dimensions a
  prompt leans on and neglects, raw and expanded with its context, and reports the shift between
  the two readings. Stage 1 only, milliseconds per reading.
- Context expansion stage: `ContextItem`, the `ContextProvider` protocol, `StaticContextProvider`,
  `JsonlContextProvider`, `gather_context` and `expand_by_retrieval` (retrieval mode: the prompt
  whole and first, then supplied context up to a character cap).
- Optional model expansion: the `Expander` protocol and `CommandExpander`, which runs any command
  that reads stdin and writes the expansion. A separate, labelled `model` mode that falls back to
  retrieval with a note when the command fails.
- `ape-lean` command line (`--text`, JSON on stdin, `--context-file`, `--expander`, `--line`).
- `read_lean` MCP tool (raw and retrieval modes).
- Neglected dimensions are marked `least` or `unmatched`; readings on fewer than 8 known words
  are marked `thin`.
- `GeometricBridge.known_tokens()`.

### Fixed — teleology and ethics "at the floor"
Investigated after a 17k-token script that plainly stated its purpose and obligations scored
teleology and ethics at 0.10 on every pass.
- **Teleology was a bug.** Stage 1 dropped a face to the grid-centre default (weight 0.10) when
  its discriminative score was below an absolute 0.0 and its axis confidence below 0.05. Long
  texts average toward the vocabulary mean, so every score shrinks toward zero and a mid-pack
  face can sit just under 0.0: teleology scored -0.0005 against a spread of 0.005 and was thrown
  out. The cut is now relative to the spread of the twelve scores (half a standard deviation
  below their mean, never above 0.0). On that script teleology moves from 0.10 to 0.40-0.42.
- **Phase modulation had a sign error.** `score *= 0.7 + 0.3 * phase` raised negative scores and
  lowered positive ones in the least-favoured phase. Scores are now shifted to non-negative
  before modulating; the min-max normalisation that follows is unchanged by the shift.
- **Ethics was a true reading.** On the same script ethics sits 2.3-2.4 standard deviations below
  the mean of the twelve, and read paragraph by paragraph it leads in none of 169 paragraphs:
  the script's "obligations" are stated as honesty about cost and review, not in moral
  vocabulary. The 0.10 is the min-max floor (the lowest face always reads 0.10), which `lean`
  now labels `least` rather than leaving it to read as "absent".
- The 8-text literary benchmark is unchanged at 18/20 (it scores face relevance before Stage 1's
  gate and modulation); the full suite passes.

## [0.9.0] - 2026-10-07

### Changed
- The MCP server runs as one shared, supervised copy per machine through the vendored
  `shared_mcp.py` launcher (0.3.2), falling back to the plain per-session server where a
  background service cannot be set up.

## [0.8.0] - 2026-04-20

Full implementation of the five-tier roadmap from `docs/cc_genui_20260420_200730_face_importance_ranking.html`. Closes every **Fixed**-status row in the skill's collision table and adds foundation-precedence detection, directional resonance, and control-type composition reporting.

### Added — v1 · Layer B (skill: task-aware interpretation)
- Prompt Refiner skill v0.6.1 bundled with the plugin (was user-profile only).
- **Step 2.5 (Classify task type)** — establishes task type and loads a per-task face priority template (11 categories including "Execution prompt inheriting plan" from field observations).
- **Step 2.6 (Compute priority gaps)** — replaces undifferentiated "neglected dimensions" with three lists: critical gaps (H priority, low activation), acceptable neglect (L priority, low activation), diffusion candidates (L priority, high activation). Working thresholds Low<0.2 / Mid 0.2-0.55 / High>0.55.
- **Step 2.6b (Routing-collision suspicion)** — detects inhabitation-isn't-moving-the-needle cases. Status table tracks fixed vs pending collisions.
- **Step 2.7 (Pattern interventions)** — library of 12+ prompt-engineering patterns mapped to primary face activation, cost-ordered.
- **Task-Type Priority Reference** and **Pattern Intervention Reference** tables.

### Added — v2 · Layer A (engine: vocabulary disambiguation)
- 10 new `DISAMBIGUATION_ENTRIES` routing duty-bearing vocabulary (duty, owe, moral, virtue, culpable, forbidden, warrant, obligation, ought) to ethics when morally framed, and purpose to teleology when grounded in aim/goal/end context.
- Semantic bridge artifact rebuilt. Disambiguation triggers: 13 → 23; senses: 13 → 25.

### Added — v3 · Foundation-precedence flag
- New `math/precedence.py` surfacing incoherent-stance patterns:
  - `foundation_missing` — evaluative face (ethics/axiology/teleology) dominant while both ontology and epistemology are below the Low threshold.
  - `triad_cascade` — within the classical triad (teleology → ethics → axiology), a downstream face dominates while an upstream face is at floor.
- Flags surfaced in `construction_basis.precedence_flags` and `guidance.precedence_flags` for both compact and focused outputs.
- 14 unit tests in `tests/test_math/test_precedence.py`.

### Added — v4 · Directional resonance (ADR-014)
- `CUBE_PAIR_DIRECTIONS` in `graph/schema.py` — grounding face → grounded face mapping for all 6 cube pairs (ontology→praxeology, epistemology→methodology, ethics→axiology, teleology→heuristics, phenomenology→aesthetics, semiotics→hermeneutics).
- `directional_resonance` metric in `math/harmonization.py` — credits grounding face's coverage independent of grounded face density, resolving the field-observation "inherited plan" case where symmetric resonance under-reported legitimate grounding.
- Symmetric `resonance` retained unchanged for backward compatibility.
- `grounding_face` and `grounded_face` fields per harmonization pair.
- 10 new tests across schema integrity and metric behavior, including the inherited-plan pattern verification.
- `docs/adr/014-directional-resonance.md`.

### Added — v5 · Control-type classification
- `FACE_CONTROL_TYPE` in `graph/schema.py` — each of the 12 faces classified as structural / bias / mixed:
  - **structural** (4): semiotics, methodology, ontology, praxeology.
  - **bias** (5): ethics, axiology, aesthetics, hermeneutics, heuristics.
  - **mixed** (3): epistemology, phenomenology, teleology.
- New `math/control_type.py` computes per-prompt composition (structural_share / bias_share / mixed_share / dominant_control_type).
- Per-face `control_type` annotation added to coordinate output.
- Aggregate `control_type_composition` surfaced at top level and in guidance.
- 15 unit tests in `tests/test_math/test_control_type.py`.

### Changed
- Compact output extended with `control_type_composition`, `precedence_flags`, per-face `control_type`, and directional harmonization fields.
- Focused output includes `precedence_flags` and `control_type_composition` via guidance.
- Step 3, 5, 6 of the skill augmented with priority-aware reading, overlay checks, and new termination conditions.
- New "Vocabulary routing collisions are real" limitation in the skill.

### Measurement
- 8-text literary benchmark: **17/20 → 18/20**. Marx Communist Manifesto 2/3 → 3/3 (ethics rank #8 → #5). MLK I Have a Dream gained axiology in top-6.
- Field-observation validation (synthetic ethics-heavy prompt): **ethics 0.10 → 0.702, axiology 0.60 → 0.352**. The four-iteration routing collision is resolved on its specific class of prompts.
- Integration test: engineering prompt reports `dominant_control_type: structural` with 0 precedence flags; ethics-heavy prompt reports `dominant_control_type: bias` with a `foundation_missing` flag.
- **Test suite: 327 → 366 passing** (+39 new tests across precedence, directional resonance, and control type).

### Context
- v1+v2 close the routing-collision and task-awareness gaps the external (ChatGPT) review and four-iteration field observation surfaced. v3 adds the foundation-precedence check (Principle 3). v4 makes cube pairs directional (Principle 4, ADR-014). v5 adds the structural-vs-bias distinction (Section 4 of the report) as explicit output.
- Remaining known limitations (documented in the skill's status table): semiotics↔hermeneutics vocabulary lockstep, aesthetics/semiotics "form/shape" ambiguity. Not addressed in 0.8.0; each needs its own disambiguation-entry pass with benchmark verification.

## [0.7.1] - 2026-04-17

### Added
- `skills/prompt-refiner/SKILL.md` — shipped with the plugin so installing APE now installs the companion refinement skill. Previously lived only in the user profile.

### Changed
- Prompt Refiner skill (v0.5.0) updated from real-world usage observations:
  - New "Register competition" limitation: a text has one primary register and attempting to equally activate all 12 faces dilutes all of them. Refinement targets the register the task requires, not uniform engagement.
  - "Inhabit, don't name" reframed as the primary diagnostic for a face at ~0.10 — the floor is a signal that the text describes the dimension from outside rather than speaks from inside it, not a measurement ceiling.
  - New "Coherence declines with breadth" limitation: the central gem's coherence score trades against the number of activated faces. A narrow focused register scores higher coherence than a wide mixed one. Decide the tradeoff before optimizing.
  - Step 1 softened: "inhabit every dimension you know how to reach" replaced with register-aware guidance.
  - Wholeness definition corrected: no longer implies uniform 12-face engagement.
  - Step 6 adds two new plateau signals: register stabilization and coherence/breadth tradeoff resolution.

## [0.7.0] - 2026-04-16

### Added
- **BGE-large-en-v1.5 as sole embedding source** at native 1024d (ADR-013). Replaces GloVe + Model2Vec paths. Runtime remains numpy-only; BGE is a build-time dependency under a new `[build]` optional extra (`sentence-transformers`, `torch`, `wordfreq`, `nltk`).
- `wordfreq` for frequency ordering and top-N vocabulary selection — no more GloVe dependency of any kind.
- `FACE_VERNACULAR` dictionary — targeted object-level vocabulary for underperforming faces (ethics, axiology, methodology) only. Added at 4x weight in face centroid construction.
- `scripts/expand_pole_synonyms.py` — WordNet-based pole-synonym expansion proposals for human review.
- ADR-013: rationale for BGE as the sole build-time embedding source.

### Changed
- Build script rewritten (~2080 → ~770 lines). Deleted Model2Vec path, face-informed QR+PCA reduction, 400K→15K vocab trimming, OOV expansion, counter-fitting machinery. Single unified vocab.
- Questions and phrases are now encoded as **full sentences** through BGE, not as IDF-weighted word-vector averages.
- `face_relevance` uses **IDF² weighting** — rare face-specific vocabulary dominates the weighted average; common tokens no longer drown signal.
- 20% per-face column centering applied at artifact load — corrects systematic bias where "specific" face centroids (ethics, methodology) accumulated negative bias from generic tokens.
- Cube-pair contrast dampening **disabled**: the mechanism punished legitimate co-activations (ethics+axiology on moral rhetoric, epistemology+methodology on scientific texts). Re-enable only if evidence supports it.
- `docs/specs/semantic-bridge-algorithms.md` updated for BGE pipeline.

### Measurement
- Benchmark: `scripts/benchmark_8texts.py` score improved from **13/20 → 17/20** (+31%).
- Aesthetics moved from rank #10 to #1 on Aristotle's Poetics; methodology now hits top-6 on Newton; phenomenology-dominates-everything ceiling broken.

### Removed
- GloVe download/loading code paths.
- Model2Vec integration and PCA reduction machinery.
- `select_runtime_vocab` 400K→15K trimming (vocab is assembled directly from what's needed).
- `expand_vocab_by_question_proximity` OOV expansion pass.
- Counter-fitting SGD (retired pending evidence that contextual embeddings still benefit).

## [0.6.0] - 2026-04-13

### Added
- Synthesis/guidance layer in construction bridge (Stage 8): dominant dimensions, neglected dimensions with gap statements, strongest harmonization pair with cube pair concern, plain-language summary.
- Focused output mode: `create_prompt_basis(focused=true)` returns ~3KB guidance-centric output instead of ~695KB full pipeline data.
- `interpret_basis` MCP tool: takes construction basis JSON and returns markdown-formatted interpretation with dominant dimensions, gaps, and strongest resonance.
- `ape://examples` MCP resource: 4 annotated example intents demonstrating engine output interpretation.
- Per-face action guidance in `ape://axiom_manifest` resource: "If strongly activated: X. If weak: consider Y."
- `docs/GEOMETRY-NOTES.md`: latent polyhedral properties and structural capacities.
- 27 new tests: phase weighting, question position, disambiguation, phrase detection, MCP tool handlers.

### Changed
- MCP prompts rewritten with face definitions, interpretation guidance, and usage instructions.
- External surface: 4 tools (was 3), 4 resources (was 3), 4 prompts.
- 327 tests (up from 300).

### Fixed
- Dead causal propagation code removed (~40 lines).
- Float equality guard in gem computation (`== 0` → `< 1e-10`).
- Raw discriminative scores captured before phase mutation in intent parser.
- Test fixture expanded SYMMETRIC_RELATIONS for production graph parity.
- Consistent ALL_FACES fallback in face_relevance no-match paths.

## [0.5.0] - 2026-04-09

### Added
- Phase-aware face weighting: 3 phase centroids (comprehension/evaluation/application) provide 30% modulation on face relevance scores. Pre-computed per-word phase similarity matrix.
- Expanded contextual disambiguation: 15 trigger words with 15 context-aware senses (up from 8/10). Covers physics→methodology, drama→aesthetics, rhetoric→semiotics contexts.
- Per-face question position matching: pre-computed per-word best-matching question within each face. Phase 2 blends axis projection (40%) with question-matched position (60%).
- Question-guided vocabulary expansion: 15K→20K words selected by proximity to 1728 construction question embeddings (not generic frequency). Covers literary/archaic terms like "imitation", "catharsis", "sovereignty".
- Benchmark script (scripts/benchmark_8texts.py): 8-text literary benchmark across Shakespeare, Genesis, Marx, MLK, Newton, Aristotle, Tao Te Ching, Descartes.
- Model2Vec integration (conditional): if distilled sentence transformer exists at build time, uses Model2Vec vectors instead of GloVe. Currently disabled (GloVe outperforms for this domain).
- Semantic bridge algorithm specification (docs/specs/semantic-bridge-algorithms.md).
- `/pre-release` and `/release` project commands.
- `/research-semantic-improvement` research command.

### Changed
- Contrastive cube-pair dampening: 30% score transfer within each complementary pair, enforcing theoretical/applied distinction.
- Synonym decontamination: refined pole synonyms for Ethics, Aesthetics, Teleology, Axiology, Phenomenology, Praxeology to reduce cross-face vocabulary overlap.

### Performance
- Literary text benchmark: 18/20 expected faces in top 6 (up from 14/20 at v0.4.0 keyword-only baseline).
- Remaining 2 misses (MLK teleology, Newton methodology) are at the fundamental limit of word-level static embeddings.
- 300 tests passing (up from 261).

## [0.4.0] - 2026-04-07

### Added
- Geometry-integral intent parser: the parser IS the Construct's inference machinery running in reverse. Phase 1 projects intent onto face centroids (discriminative cosine similarity). Phase 2 projects onto axis direction vectors (high_pole - low_pole). Phase 3 maps scalars to grid via polarity convention.
- GloVe 6B 100d semantic bridge: 15K-word vocabulary with pre-computed face similarity and axis projection matrices. Built at dev time, ships as ~2MB numpy artifacts. Zero ML runtime dependencies.
- Contextual disambiguation table: 8 polysemous trigger words (state, compelled, right, deep, forces, heaven, tragedy, action) with 10 context-aware senses. Overrides face/axis scores when >= 2 context indicator words are present.
- N-gram phrase embeddings: 92 curated phrases (domain replacements, pole pair bigrams, philosophical key phrases). Greedy longest-match tokenizer with surface-to-canonical mapping.
- Contrastive cube-pair dampening: within each complementary pair, transfers 30% of score difference from weaker to stronger face.
- 46 pole synonym clusters (~320 curated words) for GloVe centroid construction.
- GeometricBridge class (replaces SemanticBridge): face_relevance() + axis_projection() with disambiguation and phrase support.
- 39 new tests for GeometricBridge and geometry-integral parser.
- Semantic bridge algorithm specification (docs/specs/semantic-bridge-algorithms.md).
- Build script (scripts/build_semantic_bridge.py) with pole self-test validation (all 24 axes pass).

### Changed
- Intent parser no longer uses TF-IDF or keyword matching for face/position selection — replaced by geometric projection.
- Tokenizer is now unstemmed (GloVe needs word forms) with expanded stop-word list (~95 words).
- Face centroids built from authored layers only (core questions + sub-dimension labels + pole synonyms) — NOT from derived question templates.

### Removed
- Keyword-based face matching (_FACE_KEYWORDS dictionary).
- TF-IDF dependency in Stage 1 (intent parser no longer queries construct questions).
- Stemming in intent parser tokenizer.

### Performance
- Literary text benchmark: 15/20 expected faces in top 6 across 8 benchmark texts (Shakespeare, Bible, Marx, MLK, Newton, Aristotle, Tao Te Ching, Descartes).
- 300 tests passing.

## [0.3.0] - 2026-04-07

### Changed (breaking)
- **12-face rebuild**: Complete reconstruction from 10-branch/10×10 to 12-face/12×12 architecture.
- 12 philosophical domains (added Ethics and Aesthetics as distinct faces; Axiology reframed as evaluative theory).
- 12×12 grids (144 points per face, 1728 total constructs, up from 1000).
- Invariant axis meta-meaning: x = constitutive character, y = dispositional orientation.
- Polarity convention: low = constrained/foundational, high = expansive/exploratory on all axes.
- "Face" terminology replaces "branch" throughout (backward-compat aliases retained).
- Graph: 1873 nodes, 2279 edges (up from 1101/1696).
- 66 unique nexus pairs (up from 45), 132 directional gems (up from 90), 12 spokes (up from 10).

### Added
- Cube pairing model: 6 complementary pairs with harmonization through shared surfaces.
- Nexus stratification: 6 paired + 48 adjacent + 12 opposite = 66, with tier-modulated computation.
- Positional correspondence: inter-face relationships via shared coordinate system (replaces 237 declared cross-face edges).
- Harmonization module: paired face resonance scoring with bidirectional positional alignment.
- Weight-modulated activation radius in construct resolver (face relevance affects activation footprint).
- Gem magnitude incorporates positional correspondence + cube tier modulation.
- Central gem coherence uses coefficient of variation for spoke differentiation.
- Meaning hierarchy in output: corners → integration, edges → demarcation, midpoints → axial_balance, center → composition.
- Causal phase classification: comprehension (1-5), evaluation (6-7), application (8-12).
- 144 authored question templates across 5 zones (corners, edge midpoints, other edge, near-edge interior, deep interior).
- 66 nexus definitions (21 new for Ethics/Aesthetics pairs).
- 66 first-principles compliance tests covering all 12 architectural principles.
- CONSTRUCT-v2.md specification (18 core commitments, 15 sections).
- CONSTRUCT-v2-questions.md (all 144 templates).
- Work effort triad (Roadmap, WorkEffort, Results).

### Removed
- 237 declared cross-face point-to-point edges (replaced by positional correspondence).
- 5 graph algorithm modules: spectral embedding, community detection, centrality, CSP, distance (v2 geometry is regular — computation is coordinate math).
- v1 specification files: CONSTRUCT.md, CONSTRUCT-INTEGRATION.md, 12 specs/ files.
- Spectrum questions and revisited questions (v2 derives spectrum meaning from sub-dimensions).

## [0.2.0] - 2026-04-01

### Added
- 170 canonical cross-branch edges (116 COMPATIBLE_WITH + 54 TENSIONS_WITH) connecting corner constructs across all 45 nexus pairs. Each edge philosophically derived from nexus definitions with justification.
- Sub-dimensional interpretation in construction basis output: `position_summary`, `x_interpretation`, `y_interpretation` with 7 strength levels (Strongly/Leaning/Slightly/Balanced).
- Compact output mode: `compact=true` on `create_prompt_basis` returns ~2KB summary instead of ~52KB full output.
- Cross-branch edge integrity tests (7 validations: valid IDs, no same-branch, no contradictions, all nexus pairs represented, valid relations, strengths in range).
- Orchestrator tests: stress_test, triangulate, deepen (graph mutation safety verified).
- Tool tests: extend_schema add_construct/add_relation with contradiction detection.

### Changed
- Total canonical edges: 1459 → 1629 (170 cross-branch edges added).
- Direct tensions now nonzero for diverse coordinates (was always 0).
- Gem harmony computation now produces differentiated results.

## [0.1.1] - 2026-03-30

### Added
- CI/CD workflows: test matrix (Python 3.10--3.13), build verification, PyPI publishing via trusted publisher.
- SECURITY.md, CONTRIBUTING.md, CHANGELOG.md, `.editorconfig`, `py.typed` marker.

### Fixed
- MCP tool parameter types for FastMCP compatibility.
- 4 data bugs in canonical graph data; removed dead spectrum lookup code.
- 3 bugs from second code review.

### Changed
- Improved NL intent matching with per-branch TF-IDF, two-phase resolution, and diversification.
- Comprehensive `.gitignore` for Python projects.

## [0.1.0] - 2026-03-27

### Added
- Initial release of the Universal Prompt Creation Engine.
- 10-axis philosophical manifold (Ontology, Epistemology, Axiology, Teleology, Phenomenology, Praxeology, Methodology, Semiotics, Hermeneutics, Heuristics).
- 3-level schema: Axiom Layer (10 branches), Schema Layer (10x10 grids, 1000 constructs), Coordinate Layer.
- Inter-branch architecture: 90 directional nexi, 90 gems, 10 spokes, 1 central gem.
- 8-stage pipeline: Intent Parser, Coordinate Resolver, Position Computer, Construct Resolver, Tension Analyzer, Nexus/Gem Analyzer, Spoke Analyzer, Construction Bridge.
- Multi-pass orchestrator: stress_test, triangulate, deepen.
- 3 MCP tools: `create_prompt_basis`, `explore_space`, `extend_schema`.
- SQLite persistence with canonical/user data separation.
- Spectral embedding cache and TF-IDF cache with lifecycle management.
- 12 Architecture Decision Records.

[0.8.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.7.0...v0.8.0
[0.7.1]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/JoshuaRamirez/advanced-prompting-engine/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/JoshuaRamirez/advanced-prompting-engine/releases/tag/v0.1.0
