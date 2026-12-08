# Architecture decisions

Dated record of key technical and design decisions for Codebase Lessons. For current component boundaries, see [ROADMAP.md](ROADMAP.md). For current implementation status, see [STATUS.md](STATUS.md).

## Pin each reader to an immutable course build

A successful build publishes its manifest by replacing `current.json`. New readers start on that build. SQLite associates each reader cookie with a build ID, a lesson ID and a set of understood lessons. Existing readers can resume the same content even when the author publishes a different lesson order or removes a lesson from a newer build. The course directory retains older builds for these readers.

## Self-contained LessonScript schema and prototype-first sequencing - 2026-12-06

`LessonScript` embeds the referenced `Claim` records (with their verified `Excerpt`s) copied from the input `CodeAnalysis`, assigns stable scene (`S1`...) and clarification topic (`T1`...) IDs, restricts `visual_type` to the three reusable compositions (`code_trace`, `step_table`, `formula`), and validates on reload that every `claim_id` across scenes, `worked_example` and `clarification_topics` resolves locally.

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

Milestones 1–5 deliver the full backend, clarification loop and desktop UI in text-only mode before Milestone 6 adds Fish S1-mini narration and Motion playback.

Voice synthesis, timing alignment and animation add high iteration cost and hide factual defects behind polish. Validating accuracy, clarification distinctiveness and held-out reconstruction scores on plain text first avoids redoing media work when prompts or schemas change.

## Strip unsupported JSON Schema keywords on the wire while enforcing locally - 2026-12-06

`_transport_schema` removes string length bounds (`minLength`, `maxLength`), numeric bounds (`minimum`, `maximum`) and array size bounds (`minItems`, `maxItems`) from the schema sent to the provider. The Pydantic models enforce those bounds when parsing responses and loading saved files.

This keeps compatibility with strict structured-output servers that reject numeric/length schema constraints without weakening local validation.
