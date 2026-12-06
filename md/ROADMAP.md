# Technical roadmap

Updated: 2026-12-06. This file defines technical milestones, package boundaries, data ownership and completion criteria. For product framing, UX direction and experiment design, see [CONTEXT.md](CONTEXT.md). For current progress and verification results, see [STATUS.md](STATUS.md).

## Delivery strategy

Build one milestone at a time in a modular monolith:

- **Milestones 1–4:** Python backend verified through CLI, unit/integration tests and HTTP.
- **Milestone 5:** Desktop frontend in text-only mode against the live HTTP API.
- **Milestone 6:** Local voice synthesis, measured cue timing and synchronized Motion playback.

## Milestones

| Milestone | Scope | Done criteria |
| --- | --- | --- |
| **1. Source code analysis** | Implement `codebase-lessons analyze-code` in `code_analysis/`: read selected files from a full Git commit ID, send numbered lines with the question to an OpenAI-compatible model, validate schema and citation bounds, save `code-analysis.json`. | Deterministic tests cover valid citations, invalid ranges/paths, dirty working trees, transport schema normalization and saved-analysis reload validation. Reviewed pilot output accurately attributes sorting to `operating_points`, loop stop-on-first-failure to `capacity`, and `None` return conditions. |
| **2. Lesson script generation** | Freeze the 12 held-out scoring cases in `evaluation/` outside generator prompts. Implement `codebase-lessons write-lesson-script` in `lesson_scripts/` consuming a validated `CodeAnalysis`. | Generated capacity script includes explanation, worked example, valid claim IDs and 2–3 clarification topics. Unknown claim IDs fail validation. Plain-text review confirms why level 2 is selected when level 4 fails and level 8 passes. |
| **3. Course publishing and API** | Implement `codebase-lessons build-course <config>` and `codebase-lessons serve-course <course-dir>` (`course_publishing/`, `learner_feed/`, `api.py`). Build level assessment, capacity selection and GPU cost lessons in order. Serve via FastAPI; store viewer identity, position and reactions in SQLite. | HTTP client can read all three lessons, advance, mark understood and resume the exact position after server restart. A failed rebuild leaves the last published course readable. |
| **4a. Single-topic clarification** | Select one topic through the API, call `lesson_scripts/` directly with selected claims and previous script, and return a source-backed text follow-up. | Follow-up produces a genuinely distinct, cited explanation compared with the base lesson (e.g. tracing where the loop stops on "First failure"). |
| **4b. Reliable async clarification** | Move clarification generation to a background job in `learner_feed/`. Persist feedback and job atomically, publish once, and append the new lesson ID to the viewer's feed. | API tests cover duplicate clicks (deduplication), failed generation recovery and server restart resilience. |
| **4c. Clarification coverage & eval** | Cover every base-lesson topic button, add "Break this down" (two shorter steps on the same point), freeze base scripts and run the independent AI evaluation harness. | Distinct topic buttons yield distinct teaching content; frozen scripts and baseline conditions are scored across three fresh runs against the 12 held-out cases. |
| **5. Desktop text-mode site** | Build the TypeScript/Vite desktop feed (`web/src/course_feed/`) against the HTTP API: single-stage view, code/table rendering, course rail, clarification actions, wheel/keyboard navigation. | Viewer can read lessons, trigger clarifications, switch lessons and restore saved position across reloads. Verified at `1440×900`, `1280×720` and narrow widths without audio dependencies. |
| **6. Narrated animated playback** | Add `lesson_audio/` (Fish S1-mini synthesis, utterance cache, measured cue timing) and `web/src/lesson_player/` (three Motion compositions synced to audio clock). Prove one full lesson first, then extend to all base lessons and clarifications. | All three lessons play with intelligible speech, legible code and synchronized highlights through pause, seek, reduced motion and lesson switching; browser test verifies old audio stops and variants appear once after refresh. MP4 export is optional. |

## Architecture and package layout

Use one installable Python package with feature modules communicating through typed Python functions and Pydantic models. CLI, HTTP API and background workers reuse the same domain functions. Create each directory only when its milestone needs working code.

```text
pyproject.toml
src/codebase_lessons/
  cli.py                  # Command-line entry point
  model_client.py         # Shared OpenAI-compatible Chat Completions transport
  code_analysis/          # Git blob snapshots, analysis prompt, claims and citations
  lesson_scripts/         # Script prompt, scene schema and clarification choices
  course_publishing/      # Build pipeline, immutable builds and course manifests
  learner_feed/           # SQLite viewer state, feedback, clarification jobs and retries
  api.py                  # FastAPI routes for course reads and viewer actions
  lesson_audio/           # Local Fish synthesis, utterance cache and cue timing
tests/                    # Unit, contract, API and end-to-end tests
web/src/
  course_feed/            # Desktop navigation, text lessons and feedback controls
  lesson_player/          # Scene compositions, audio clock and Motion sync
evaluation/               # Independent reviewer runner, scoring and held-out cases
```

### Data ownership and flows

- **Schema ownership.** `code_analysis/` owns `AnalysisDraft` and `CodeAnalysis`; `lesson_scripts/` consumes `CodeAnalysis` and owns the scene/script contract. Each feature keeps its prompt beside the validator for its output. `course_publishing/` owns immutable lesson artifacts and course manifests on disk. `learner_feed/` owns viewer-scoped SQLite tables. `evaluation/` reads frozen outputs independently.
- **Immutable publication.** Lesson builds are written atomically to disk and published into manifests only once all referenced assets exist. In Milestone 6, a separate playback manifest attaches audio paths, captions and cue times to an existing lesson ID without mutating the text script.
- **Clarification lifecycle.** `api.py` passes a viewer's selected topic to `learner_feed/`, which records feedback and queues a deduplicated job. The worker calls `course_publishing/` to build a variant from the saved `CodeAnalysis` and previous script (via `lesson_scripts/`), publishes the new lesson ID and appends it to the requesting viewer's feed.

### Component contracts

| Component | Inputs | Outputs and invariants |
| --- | --- | --- |
| `code_analysis` | Repo path, full commit ID, question, repo-relative file list | Reads Git blobs directly; validates citations and line counts; emits `code-analysis.json` with ordered claims, excerpts and `open_questions`. |
| `lesson_scripts` | Validated `CodeAnalysis`, objective (plus selected concept & previous script for clarifications) | Calls OpenAI-compatible API; validates claim ID references; emits `lesson-script.json` with scenes (`narration`, visual type, visible values, cue & claim IDs) and 2–3 base topic choices. |
| `course_publishing` | Course config, generated scripts and assets | Persists immutable lesson directories and atomic course manifests; failed builds never corrupt the active published course. |
| `learner_feed` + `api` | Published course, viewer identity, progress & feedback events | Serves ordered feed and lesson payloads over HTTP; persists progress/feedback/jobs in SQLite; runs local worker for clarification variants. |
| `lesson_audio` + `lesson_player` | Validated script, cited excerpts, local voice profile | Synthesizes and caches audio via Fish S1-mini, writes playback manifest with measured cue timestamps, and renders synchronized HTML/CSS + Motion scenes at native display resolution. |

## Stack and technical constraints

- **Backend:** Python 3.12+, Pydantic v2 (`strict=True`, `extra="forbid"`), FastAPI + SQLite (starting Milestone 3), standard-library HTTP client unless a clear need justifies adding a dependency.
- **Frontend:** TypeScript, Vite and Motion (starting Milestone 5–6).
- **TTS runtime:** Kept in its own isolated local environment (WSL / GPU), invoked by `lesson_audio/` with deterministic cache keys (`text`, voice profile, model version, synthesis settings).
- **Provider configuration:** All LLM endpoints, models and keys come from environment variables or CLI flags; no provider defaults are hardcoded in source.
- **Testing layers:** Deterministic unit/integration tests (temporary Git repos, fixed/mock HTTP clients) run via `pytest` without network or GPU access. Live LLM, local Fish synthesis and browser playback checks run separately as milestone verification.
