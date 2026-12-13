# Architecture decisions

Dated record of key technical and design decisions for Codebase Lessons. For current component boundaries, see [ROADMAP.md](ROADMAP.md). For current implementation status, see [STATUS.md](STATUS.md).

## Carry a single preset through lesson production

The course and standalone script commands choose one of four formats. The script stores the preset so narration and video follow the same teaching style and pacing. The playback file carries that selection into both Remotion entry points. Missing presets default to `microlearning` for compatibility with existing courses.

Speech speed belongs to the preset. Version 2 scripts use the current rates and themes. Unversioned scripts and version 1 retain the original rates and graphite palette to preserve cached audio. The player can preview other themes without modifying the playback file used for export.

Analysis depends on the source snapshot and question. A preset change affects the writer's instructions, so only the script needs a new model call. Each build records request and file hashes in `generation.json` and validates matching files before reuse. Audio takes are keyed by the actual synthesis request, including any speed adjustment.

## Generate narration through the Fish Audio API

Use the hosted voice library to audition voices without maintaining local model weights or a GPU runtime. Python sends the narration text and voice ID, sets the model explicitly and rejects unknown model names before sending a request. The free model is the default. Credentials stay in the authoring environment.

The script writer and the [Fish Audio Scriptwriter skill](../src/codebase_lessons/lesson_scripts/fish-audio-scriptwriter/SKILL.md) share a speech guide. Store delivery controls in scene narration so a single authored passage drives both speech and captions. Derive the reader transcript by removing the lesson controls while retaining spoken words and literal code indexes.

Cache a WAV per distinct synthesis request and model. Measure its duration from the sample count and sample rate. Publish the playback manifest only after every scene is available, so an interrupted run can resume while the previous lesson stays playable. The Remotion `Narration` component reads the resulting timeline independently of the visual templates.

## Use Remotion for narrated lessons

Build one React and TypeScript composition in `web/` for the [Remotion Player](https://www.remotion.dev/docs/player) and optional MP4 export. The feed can play a clarification as soon as its script, audio and timing data are ready. Encoding a video file is optional.

Map each scene's `visual_type` to a shared component. Questions, predictions and recaps share a statement layout. Data flows and call paths share a diagram. Context, counters, comparisons, code, tables and formulas have dedicated layouts. Pass the validated lesson and playback manifest as [composition inputs](https://www.remotion.dev/docs/parameterized-rendering). Convert absolute narration cue times to frames once. Derive the active caption, highlighted line and visible calculation step from the current frame so seeking restores the same state as continuous playback.

[HyperFrames](https://github.com/heygen-com/hyperframes) also supports reusable HTML compositions, an embedded player and MP4 export under Apache 2.0. Its [player](https://hyperframes.heygen.com/packages/player) hosts the composition in an iframe. Remotion lets the feed pass typed lesson data directly to React components and use the same component tree for export. The trade-offs are a React dependency and [Remotion's licensing terms](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md), which can require a paid license for larger commercial organizations.

### Share the playback timeline across preview and export

Bundle the ordered visual values and the code scenes' cited excerpts with each measured narration cue. This keeps the MP4 tied to the script that produced the audio when the course is rebuilt. The preview and renderer both use the same frame rate, caption groups and absolute scene boundaries. Code traces match literal fragments first, then shared identifiers in the cited lines. This highlights related source text without executing lesson code.

The export command stages only the manifest's WAV files, checks their durations and renders to a temporary output in the destination directory. The final file replaces the previous MP4 after encoding succeeds.

## Pin each reader to an immutable course build

A successful build publishes its manifest by replacing `current.json`. New readers start on that build. SQLite associates each reader cookie with a build ID, a lesson ID and a set of understood lessons. Existing readers can resume the same content even when the author publishes a different lesson order or removes a lesson from a newer build. The course directory retains older builds for these readers.

## Self-contained LessonScript schema and prototype-first sequencing - 2026-12-06

`LessonScript` embeds the referenced `Claim` records (with their verified `Excerpt`s) copied from the input `CodeAnalysis`, assigns stable scene (`S1`...) and clarification topic (`T1`...) IDs, restricts `visual_type` to the supported layouts, and validates on reload that every `claim_id` across scenes, `worked_example` and `clarification_topics` resolves locally.

Keeping `lesson-script.json` self-contained lets downstream publishing, HTTP API routes and the desktop feed serve and validate a lesson without re-joining `code-analysis.json`, while flat `list[str]` fields in `LessonScriptDraft` preserve strict `json_schema` compatibility across OpenAI-compatible servers. The capacity pilot exercises the script writer on a reviewed analysis. The separate 12-case set in `evaluation/` is reserved for reconstruction scoring in Milestone 4c.

## Keep provider configuration out of source and README - 2026-12-06

`codebase-lessons analyze-code` requires `--base-url` / `OPENAI_BASE_URL` and `--model` / `OPENAI_MODEL`, with optional `OPENAI_API_KEY` (for servers requiring authentication). Hardcoded gateway URLs, default model IDs and provider-specific key variable names were removed from `cli.py`, tests and `README.md`.

Requiring an explicit base URL rather than silently defaulting to a public endpoint prevents accidentally sending a custom gateway's key to the wrong host if an environment variable is omitted, while keeping local OpenAI-compatible servers working without auth.

## Split repository docs into README, AGENTS and four md/ files - 2026-12-06

The original monolithic plan (`md/plans/adaptive-codebase-course.md`) mixed architectural milestones, product/UX direction, pilot experiment details and post-hoc Milestone 1 delivery notes. Documentation is now split by audience and rate of change:

- `README.md`: public overview, quick setup and navigation.
- `AGENTS.md`: stable repository rules and verification workflow for coding agents.
- `md/CONTEXT.md`: product design, UX/visual direction, local TTS target and experiment methodology.
- `md/ROADMAP.md`: purely technical milestones, package layout and component contracts.
- `md/STATUS.md`: factual implementation state, verified checks and known gaps.
- `md/DECISIONS.md`: dated rationale for significant choices.

Detailed task plans belong in `md/plans/` only when a specific milestone needs one.

## Read source files directly from Git object database - 2026-12-06

`code_analysis/snapshot.py` reads files via `git ls-tree` and `git cat-file blob` at a full SHA-1 or SHA-256 commit ID while stripping inherited repository-location Git environment variables (`GIT_DIR`, `GIT_WORK_TREE`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, etc.).

Reading blobs directly guarantees that uncommitted edits in a working tree cannot silently alter evidence or line numbers, and ensures every saved `code-analysis.json` is reproducible from its recorded commit ID.

## Separate code analysis from lesson script generation - 2026-12-06

Source grounding (`code_analysis/`) and pedagogical writing (`lesson_scripts/`) are two separate LLM stages connected by a strict Pydantic contract (`CodeAnalysis`).

Splitting factual extraction from teaching prose allows every claim and citation range to be mechanically verified against the pinned source before any lesson script or clarification variant is generated, and allows one reviewed analysis to power multiple follow-up explanations.

## Prove text lessons before building audio and animation - 2026-12-06

Steps 01–05 establish the text course and reader API. Steps 06–08 prepare narration and measured timings for Remotion playback in Step 09.

Voice synthesis, timing alignment and animation add high iteration cost and hide factual defects behind polish. Validating accuracy, clarification distinctiveness and held-out reconstruction scores on plain text first avoids redoing media work when prompts or schemas change.

## Strip unsupported JSON Schema keywords on the wire while enforcing locally - 2026-12-06

`_transport_schema` removes string length bounds (`minLength`, `maxLength`), numeric bounds (`minimum`, `maximum`) and array size bounds (`minItems`, `maxItems`) from the schema sent to the provider. The Pydantic models enforce those bounds when parsing responses and loading saved files.

This keeps compatibility with strict structured-output servers that reject numeric/length schema constraints without weakening local validation.
