# Project context

Codebase Lessons builds an adaptive course from an author's questions and selected source files at a pinned Git revision. Instead of asking readers to piece together how a codebase works from raw files or static documentation, the system generates short, source-grounded lessons (60–120 seconds each) and lets learners request targeted clarifications on specific concepts.

For technical milestones and package boundaries, see [ROADMAP.md](ROADMAP.md). For current implementation progress, see [STATUS.md](STATUS.md).

## Product concept

A course is built in two distinct stages:

1. **Evidence extraction (`analyze-code`).** The author supplies a repository, full Git commit ID, question and file list. The analyzer reads those exact blobs from Git, produces concise ordered claims backed by validated line-level excerpts, and lists open questions the selected files cannot answer.
2. **Adaptive lesson delivery.** Reviewed claims feed a script writer that generates structured scenes (explanation, worked example, claim references and 2–3 clarification topics). Learners step through one lesson at a time in a desktop feed and can trigger topic-specific follow-ups or a finer breakdown ("Break this down") without leaving the feed.

The text backend proves factual grounding and clarification quality first; narrated audio and synchronized animations are added only after the text lessons pass verification.

## Pilot experiment scope

The pilot target is **SUE AI Infra — Benchmarking 2.0** at Git revision `2de345663a9310e5c17af21deaa3b4403afa1912`, covering three ordered lessons:

1. **Level assessment** — pass/fail evaluation of each benchmarked concurrency level.
2. **Capacity selection** — primary pilot topic ("How does SUE select a capacity level?", `benchmark/gpu/evidence.py`), verifying that sorting is attributed to `operating_points`, that `capacity` walks its input in order and stops at the first failing level, and when it returns `None`.
3. **GPU cost estimation** — cost calculation and rounding rules used by SUE.

## Desktop UX and visual direction

- **Layout.** A compact left navigation rail shows the project, lesson titles and current position. One large lesson stage sits in the center with an action rail beside it for clarification actions, while title, captions, audio controls and progress stay in fixed positions. At `1440×900`, a code excerpt and its worked example share a scene; at laptop widths (`1280×720`), navigation collapses before code shrinks; narrow viewports stack the example and code.
- **Interaction.** Mouse wheel, trackpad, up/down arrows and previous/next buttons advance one lesson at a time. Space toggles play/pause; seek, mute and captions support both mouse and keyboard. Only the active lesson plays, viewer position persists across reloads, and first-visit autoplay blocks surface an explicit play/unmute control.
- **Art direction.** Graphite canvas, warm-white typography, cyan for the active execution step, restrained coral for a failed check. Instrument Sans for narration and UI, IBM Plex Mono for code and metrics. Each beat keeps one clear focal point, generous code size and a dedicated caption band below the visual.
- **Motion language.** Three reusable frontend compositions: a traced code excerpt, a step-through table and a numeric formula. The script writer selects the composition, evidence and visible values; the frontend owns layout, color, easing and transitions. For example, capacity selection steps a highlight down the load table, updates the saved candidate at levels 1 and 2, stops at failed row 4 and highlights the matching `break`; GPU cost animates known inputs into the formula and reveals the unit with the result.
- **Timing.** Actual audio playback time drives the timeline clock (including across pause, seek and lesson changes). Utterances use measured cue boundaries, and reduced-motion mode applies the same highlighted states instantaneously. Reference: [Motion playback controls](https://motion.dev/docs/animate).

## Local Fish Audio narration (Milestone 6)

- **Target voice.** An original, warm, expressive female anime-style narrator speaking clear English, built from a clean reference recording and verbatim transcript with synthesis permission. Audition 2–3 candidate readings on the same technical passage, evaluating naturalness, pronunciation of code identifiers and numbers, timbre stability across scenes and listener preference over a full lesson.
- **Runtime and hardware target.** Start with Fish **S1-mini** in a dedicated pinned runtime under WSL on an RTX 5070 (12 GB VRAM), since upstream S2-Pro and Drama 3 requirements exceed 12 GB in documented configs. Record peak VRAM, synthesis time and chosen parameters from a short test passage before synthesizing a full lesson. References: [S1-mini model](https://huggingface.co/fishaudio/s1-mini), [S1-mini reference app](https://huggingface.co/spaces/fishaudio/s1-mini/blob/main/app.py), [Fish Speech hardware requirements](https://github.com/fishaudio/fish-speech/blob/main/docs/en/install.md).
- **Offline portability and caching.** Any hosted preset auditioned on `fish.audio` must be verified as a locally reproducible reference or local weights by synthesizing the same line offline after setup. Store the local profile, provenance and transcript; cache utterances by text, voice, model version and settings; pre-generate base lessons so opening the feed never waits on synthesis. Reference: [Fish Speech API client](https://github.com/fishaudio/fish-speech/blob/main/tools/api_client.py).
- **Fallback.** If reference-conditioned narration drifts or strains over a complete lesson, evaluate a small fine-tune on clean licensed recordings and compare it against reference conditioning on identical unseen passages before switching.

## Evaluation and experiment design

### Held-out reference cases

Before generating lesson scripts, freeze 12 held-out scoring cases (4 per pilot topic): an ordinary input, a boundary case, a missing/empty input supported by the function, and a plausible wrong interpretation. Record inputs, applicable fields and expected outputs directly from the pinned SUE code, and keep all 12 cases strictly outside generator prompts and example content:

- **Capacity:** pair two cases where all tested levels pass — one where the highest level equals the configured server limit (reason = server limit) and one where the server limit is higher (same concurrency, flagged as a lower bound). Score concurrency, reason and lower-bound flag together.
- **Level assessment:** score pass/fail per supplied level.
- **GPU cost:** score field presence and value at SUE's rounding precision.

### Accuracy and clarification checks

- Trace every substantive claim in the three base scripts to its cited code and verify all worked examples before freezing the scripts. In Milestone 6, verify that narration, visible values and highlighted lines stay aligned during playback; evaluate any meaning-changing revision separately.
- Generate one real follow-up per clarification topic button per base lesson, recording the selected label, claim and explaining scene. Compare follow-ups within the same lesson and revise labels or prompts if two choices produce interchangeable explanations.

### Independent AI evaluation

Compare three conditions using the same reviewer model, task, settings and response budget across three fresh runs each:

1. Frozen lesson scripts and viewer-visible content
2. Benchmarking 2.0 sections of SUE's `benchmark/README.md`
3. Task alone (baseline)

In each run, freeze the reviewer's reconstructed rules before revealing case inputs in a separate prediction pass; only the scorer sees reference answers. Report fully correct cases out of 12, topic breakdowns out of 4, field-level errors and missed rules. Any failure case that guides a script revision becomes a regression test and is replaced with a fresh held-out case for final scoring.

### Human understanding study

If developer participants are available, compare the finished adaptive video course against documentation using a within-subject design: each participant covers two comparable topics (one per format), alternating topic assignment and order across participants. Measure multiple-choice accuracy on fresh examples, elapsed time and delayed recall after several days; log clarification requests separately from scored answers. This estimates the overall format difference (isolating the clarification button itself would require a separate study). If no participants are available, report the AI reconstruction scores and clarification checks and leave the human learning question open.
