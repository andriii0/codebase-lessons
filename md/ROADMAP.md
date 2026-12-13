# Project Roadmap

Defines the step-by-step build sequence, package boundaries and completion criteria. For product framing, visual direction and evaluation methodology, see [CONTEXT.md](CONTEXT.md). For current verified state and known gaps, see [STATUS.md](STATUS.md).

## Goal and delivery order

Build Codebase Lessons one concrete, verifiable slice at a time:

1. **Core backend (Steps 01–05):** source-grounded analysis, lesson scripts, versioned course publishing and local HTTP API with SQLite progress.
2. **Voice first (Steps 06–08):** use the Fish Audio API, pick 1–2 strong anime-style narrator voices on real technical script text, and measure real utterance durations before building visuals.
3. **Visual / video generator (Steps 09–11):** prove one complete narrated lesson first, tune pacing and legibility, then generate all three SUE pilot lessons.
4. **TikTok-style web platform and clarifications (Steps 12–14):** build the interactive lesson feed over the existing HTTP API, then wire on-demand topic clarifications and background jobs only where latency requires them.
5. **Independent evaluation (Step 15):** score frozen lessons against the 12 held-out SUE cases once the end-to-end lesson experience works.

## All steps

`[x]` = completed and verified. `[ ]` = not completed.

### Core backend
- [x] 01. Analyze selected files from a pinned Git commit.
- [x] 02. Generate self-contained lesson scripts from verified analysis.
- [x] 03. Freeze 12 held-out scoring cases for the SUE pilot.
- [x] 04. Build and publish versioned courses with interactive config creation.
- [x] 05. Serve published courses and persist reader progress over HTTP.

### Voice synthesis (Fish Audio)
- [ ] 06. Connect the Fish Audio API and synthesize a first test clip.
- [ ] 07. Audition and select 1–2 anime-style narrator voices on real lesson text.
- [ ] 08. Synthesize and cache full-lesson narration with measured scene timings.

### Visual / video generator
- [ ] 09. Build one complete narrated lesson with Remotion.
- [ ] 10. Review the prototype lesson end-to-end and tune script pacing for speech.
- [ ] 11. Generate narrated visual lessons for all three SUE pilot topics.

### Web platform and clarifications
- [ ] 12. Build the TikTok-style web feed over the existing HTTP API.
- [ ] 13. Add on-demand topic clarifications directly from the feed.
- [ ] 14. Add "Break this down" and background clarification jobs if needed.

### Independent evaluation
- [ ] 15. Run the independent evaluation harness on the 12 held-out SUE cases.

## Step descriptions

### 01. Analyze selected files from a pinned Git commit

**Purpose:** ground every downstream explanation in exact source lines rather than uncommitted edits or memory.

Implement `codebase-lessons analyze-code` (`code_analysis/`) to read files directly from Git's object database at a full commit SHA, request structured claims with line citations from an OpenAI-compatible model, validate line bounds and save `code-analysis.json`.

**Completed:** `code_analysis/` and `model_client.py` pass deterministic unit and local-HTTP CLI tests covering citations, dirty working trees, schema normalization and reload validation.

### 02. Generate self-contained lesson scripts from verified analysis

**Purpose:** separate factual extraction from teaching prose while keeping every scene traceable to cited code.

Implement `codebase-lessons write-lesson-script` (`lesson_scripts/`) consuming a validated `CodeAnalysis` to produce `lesson-script.json` with scenes (`code_trace`, `step_table`, `formula`), a worked example, 2–3 clarification topics and embedded cited claims.

**Completed:** `lesson_scripts/` rejects unknown claim IDs, duplicate cues/labels and claimless analyses; the SUE capacity pilot passed live review against the pinned source.

### 03. Freeze 12 held-out scoring cases for the SUE pilot

**Purpose:** keep an untouched evaluation set outside generator prompts and fixtures before tuning lessons further.

Store 12 inputs and verified reference answers in `evaluation/` (four each for level assessment, capacity selection and GPU cost across ordinary, boundary, missing/empty and plausible-wrong cases).

**Completed:** `evaluation/case-inputs.json` and `evaluation/reference-answers.json` are frozen and verified against the pinned SUE functions at `2de345663a9310e5c17af21deaa3b4403afa1912`.

### 04. Build and publish versioned courses with interactive config creation

**Purpose:** assemble multi-lesson courses atomically so a failed generation never breaks an active course.

Implement `create-course-config` (`course_config_cli.py`) and `codebase-lessons build-course` (`course_publishing/`), with local `.env` configuration and bounded retries honoring `Retry-After`.

**Completed:** immutable build directories, atomic `current.json` publication, literal path handling, scoped `.env` credentials and the SUE pilot config (`examples/sue-course.json`) are implemented and tested.

### 05. Serve published courses and persist reader progress over HTTP

**Purpose:** expose courses and per-reader state through a clean API that the web platform can consume directly.

Implement `codebase-lessons serve-course` (`api.py`, `learner_feed/`) with FastAPI and SQLite, pinning each reader cookie to an immutable build and persisting position and understood marks across restarts.

**Completed:** `/feed`, `/lessons/{lesson_id}`, `/position/{lesson_id}` and `/understood/{lesson_id}` are verified through local HTTP integration tests across restarts and rebuilds.

### 06. Connect the Fish Audio API and synthesize a first test clip

**Purpose:** confirm the selected voice works with the hosted speech API.

Configure the API key and a library voice ID in `.env`. Run `codebase-lessons narrate --text` with a short English technical line using the default free model.

**Done when:** the API returns a playable WAV and the spoken passage is intelligible.

### 07. Audition and select 1–2 anime-style narrator voices on real lesson text

**Purpose:** choose voices that sound engaging and remain intelligible on code identifiers, numbers and multi-sentence explanations.

Test 2–3 candidate anime-style voices from the Fish Audio library on the exact same technical passage from a built SUE lesson. Evaluate pronunciation of symbols and numbers (`operating_points`, `p95`, `None`), timbre stability and listening fatigue.

**Done when:** 1–2 voices are selected with their library IDs, provenance and audition settings recorded.

### 08. Synthesize and cache full-lesson narration with measured scene timings

**Purpose:** give the visual layer exact audio durations so scenes and highlights match real speech rather than estimates.

Use `lesson_audio/` to synthesize each scene of a validated `lesson-script.json` through the Fish Audio API, cache utterances by deterministic key (`text`, voice profile, model version, synthesis settings), and emit a separate playback manifest with audio paths and measured cue timings without mutating `lesson-script.json`.

**Done when:** one full SUE lesson synthesizes cleanly into cached audio plus a validated playback manifest, and re-running reuses the cache.

### 09. Build one complete narrated lesson with Remotion

**Purpose:** verify legibility and synchronization across code, tables and formulas in one lesson.

Use the [Remotion composition](DECISIONS.md#use-remotion-for-narrated-lessons) to play the SUE GPU cost lesson in the browser. The [first recorded version](first-generation-results.md) uses four scenes covering a code trace, step tables and formulas. Use the Step 08 playback manifest to time narration, captions and highlights. The `render` command exports that composition as MP4.

**Done when:** the full lesson plays in Remotion Player with readable code and captions. Pausing and seeking across scene boundaries keep the narration, captions and highlighted values aligned.

### 10. Review the prototype lesson end-to-end and tune script pacing for speech

**Purpose:** catch awkward spoken phrasing, dense visuals or timing mismatches on one lesson before scaling.

Follow the [storytelling and pacing plan](plans/lesson-storytelling.md) for one full-screen lesson. Check that the first frame matches the spoken question and that the closing answer uses the same units. Watch and listen to the prototype lesson completely. Fix any awkward symbol pronunciation, overly long sentences or visual clutter by adjusting script prompts, scene pacing or layout.

**Done when:** the reviewed lesson is pleasant to watch at normal speed and its narration, visible values and cited code stay aligned.

### 11. Generate narrated visual lessons for all three SUE pilot topics

**Purpose:** produce a full playable mini-course to load into the web feed.

Run the audio and visual pipeline across all three lessons in `examples/sue-course.json` (level assessment, capacity selection, GPU cost) and verify every lesson's playback and factual alignment.

**Done when:** all three SUE lessons are published with audio/visual assets and play cleanly without broken sync or missing files.

### 12. Build the TikTok-style web feed over the existing HTTP API

**Purpose:** deliver the actual short-form scrolling learning experience in the browser.

Build the frontend (`web/`) against `/feed`, `/lessons/{lesson_id}`, `/position/{lesson_id}` and `/understood/{lesson_id}`: single-stage lesson view, sequential wheel/keyboard/button navigation, playback controls (play/pause, seek, mute, captions), compact course rail and restored position across reloads.

**Done when:** a viewer can scroll through all three SUE lessons, mark lessons understood, reload the browser and resume at the exact lesson without overlapping audio.

### 13. Add on-demand topic clarifications directly from the feed

**Purpose:** make the course adaptive when a concept does not click.

Wire clarification topic buttons from the feed to an API endpoint that calls `lesson_scripts/` with the saved `CodeAnalysis`, previous script and chosen topic, generates its audio/visual asset, appends the new lesson to the reader's feed and shows it in the UI. Start with a direct synchronous flow before adding queue infrastructure.

**Done when:** clicking a clarification topic in the web feed produces a genuinely distinct, cited follow-up lesson and displays it cleanly in the reader's feed.

### 14. Add "Break this down" and background clarification jobs if needed

**Purpose:** improve depth and responsiveness once the core interactive loop works.

Add a "Break this down" action (splitting the current point into two shorter steps) and check that distinct topic buttons produce distinct explanations. If synchronous clarification waits feel too slow in practice, move generation into a deduplicated SQLite-backed background job in `learner_feed/` with restart recovery.

**Done when:** every clarification action produces distinct cited content and repeated clicks or generation failures do not corrupt the reader's feed.

### 15. Run the independent evaluation harness on the 12 held-out SUE cases

**Purpose:** measure whether the generated lessons actually help reconstruct SUE's rules accurately compared with existing docs.

Freeze the pilot lessons and run the independent reviewer harness in `evaluation/` across three fresh runs per condition (frozen lessons vs `benchmark/README.md` vs task-only baseline) against the 12 held-out cases. Move any failure case that guides a revision into regression checks and replace it before final scoring.

**Done when:** all three conditions are scored and recorded with per-topic breakdowns and field-level error analysis.

## Future ideas

### Executable code reconstruction

Extend the [GPU reconstruction pilot](software-quality-gpu-reconstruction.md) by asking the reviewer to implement a Python function from the lesson, documentation or task alone. Give each condition the same function signature and output contract. Freeze each implementation before revealing any test inputs. The current benchmark asks the model to predict outputs in JSON. In the new test, the runner will call the generated function on fresh cases and compare its return values with the reference implementation.

Run generated code in isolation with no network, credentials or repository access and enforce time and memory limits. Report execution failures separately from incorrect values. Keep the existing prediction scores as a baseline and the four pilot cases as regression checks.

### Vox-inspired animation in Remotion

Compare the [second lesson's paper layout](second-generation-results.md#next-comparison) with a version that animates the calculation. Keep the GPU price and token rate visible, move them into the equation and reveal the result with the narration. Hold the script, voice and speed constant. Measure whether viewers can apply the formula to a new example and explain the full-utilization assumption. Record completion and visual preference separately.


### Split-screen evaluation

After one full-screen lesson meets the Step 10 criteria, [compare it with a vertical 50/50 layout](plans/split-screen-evaluation.md). Measure viewing completion, distraction and the ability to recall and apply the lesson separately. Keep the experiment independent of course generation.

### AI-assisted course planning in the CLI

The author provides a repository. The agent inspects its structure and source code at a pinned commit, then proposes a numbered list of lessons in a suggested teaching order. Each entry shows a topic, the question it answers and the relevant source files.

The author selects lessons by number (for example, `1, 3, 5`), reviews or adjusts the outline and chooses a preset. The CLI saves the selection as a standard `course.json` for `build-course`. Authors can plan a course without knowing file paths or writing questions up front.

## Architecture and package layout

Use one installable Python package with explicit feature modules communicating through typed functions and Pydantic models. Create each directory only when its step needs working code.

```text
pyproject.toml
src/codebase_lessons/
  cli.py                  # Command-line entry point
  course_config_cli.py    # Interactive course config wizard
  model_client.py         # Shared OpenAI-compatible Chat Completions transport
  code_analysis/          # Git blob snapshots, analysis prompt, claims and citations
  lesson_scripts/         # Script prompt, scene schema and clarification choices
  course_publishing/      # Build pipeline, immutable builds and course manifests
  learner_feed/           # SQLite reader state, progress and clarification state
  api.py                  # FastAPI routes for course reads and reader actions
  lesson_audio/           # Fish Audio API synthesis, utterance cache and cue timing
  lesson_video.py         # Verify and stage one narrated lesson for MP4 export
tests/                    # Deterministic unit, contract and HTTP integration tests
web/                      # Remotion composition, browser player and lesson feed (React / TypeScript / Vite)
evaluation/               # Held-out SUE cases, reference answers and evaluation runner
```

### Data ownership and constraints

- **Schema ownership:** `code_analysis/` owns `CodeAnalysis`; `lesson_scripts/` owns `LessonScript`; `course_publishing/` owns immutable build directories and `current.json`; `learner_feed/` owns `readers.sqlite3`; `lesson_audio/` owns separate playback manifests without mutating `lesson-script.json`.
- **Stack:** Python 3.12+, Pydantic v2 (`strict=True`, `extra="forbid"`), FastAPI + SQLite, standard-library HTTP client for LLM calls; React + TypeScript + Vite with Remotion for `web/`; Fish Audio API for speech synthesis.
- **Provider configuration:** all LLM endpoints, models and keys come from `.env`, environment variables or CLI flags; no provider defaults are hardcoded in source.
- **Testing:** default `pytest` runs deterministically without external network or GPU access; live LLM, Fish Audio synthesis, video rendering and browser checks run separately as step verification.
