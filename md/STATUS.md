# Project status

See [ROADMAP.md](ROADMAP.md) for the step-by-step plan and package boundaries, and [CONTEXT.md](CONTEXT.md) for product framing and evaluation methodology.

## Current position

- **Steps 01–05 (Core backend):** Complete and verified with deterministic tests and the SUE pilot course.
  - `analyze-code` reads pinned Git blobs and produces cited `code-analysis.json`.
  - `write-lesson-script` produces self-contained `lesson-script.json` with scenes, worked example and clarification topics. If the draft only fails layout-specific label counts, one extra model request corrects the affected labels. The writer validates the result before publication.
  - 12 SUE reference cases are frozen in [evaluation/](../evaluation/).
  - `create-course` saves the interactive configuration and publishes the first build. `build-course` reuses a saved configuration.
  - `serve-course` serves the published course over FastAPI on loopback with SQLite-backed per-reader build pinning, position and understood marks.
- **Lesson formats:** The wizard and CLI offer `microlearning`, `shorts`, `beginner` and `deep-dive`. The chosen format guides the script, speech speed, theme and layout. Rebuilding with a different preset reuses matching analysis from the current build.
- **Voice direction:** The script writer loads the [Fish Audio speech guide](../src/codebase_lessons/lesson_scripts/fish-audio-scriptwriter/references/narration.md) for new lessons. Saved scripts retain the performance cues. The reader API and Remotion preview show the spoken words.
- **Narration (Steps 06–08):** The Fish Audio CLI, per-scene WAV cache and measured playback timeline are implemented.
- **Video (Steps 09–10):** Remotion Player and MP4 export share 11 scene types, captions and six themes. The [first GPU lesson](first-generation-results.md) covers capacity and two cost calculations. The [second GPU lesson](second-generation-results.md) demonstrates one estimate in 39.81 seconds and remains the demo version.
- **Continuous integration:** The [workflow](../.github/workflows/ci.yml) runs four independent jobs for Ruff, Python tests with branch coverage, web tests and build, and a real Remotion export. The [checks](../README.md#tests) publish the coverage report and the four-second test video for 14 days.
- **Software Quality:** The [GPU reconstruction comparison](software-quality-gpu-reconstruction.md) reports 3/12 and 12/12 for the two lessons. Both second-experiment controls scored 10/12. The four reused inputs support regression checks. Human understanding remains unmeasured.
- **Next up:** Connect the estimate to the SUE benchmark report. Compare full-screen designs, voice and pacing separately before scaling to three lessons. Separate input parsing from arithmetic on fresh evaluation cases.

## Implemented components

| Area | Source-backed state | Main sources |
| --- | --- | --- |
| CLI | `presets`, `analyze-code`, `write-lesson-script`, `create-course`, `build-course`, `serve-course`, `narrate` and `render` subcommands; reads local `.env` (with API keys scoped to their `.env` base URL), shell env vars and CLI flags; pre-generation destination checks and atomic writes | `src/codebase_lessons/cli.py` |
| Model client | OpenAI-compatible Chat Completions client over `urllib`; disables redirects to protect Bearer tokens; strips unsupported strict JSON Schema length/bound keywords (`min*`/`max*`); retries transient `429`/`5xx` honoring `Retry-After` up to 60s; surfaces concise HTTP errors and structured-output `refusal` reasons without leaking keys | `src/codebase_lessons/model_client.py` |
| Git snapshot reader | Reads selected repo-relative POSIX files directly from Git's object database at a full SHA-1/SHA-256 commit ID (plus `resolve_commit` for refs/tags); strips inherited Git repo env vars; rejects non-commits, duplicates, path traversal, symlinks/non-regular files, binary NUL bytes and non-UTF-8 | `src/codebase_lessons/code_analysis/snapshot.py` |
| Analysis models, prompt & orchestration | Strict Pydantic v2 contracts (`AnalysisDraft`, `CodeAnalysis`, `Claim`, `Citation`, `Excerpt`); general-purpose data-flow prompt; resolves citation ranges into exact excerpts and validates line counts, unique IDs and file membership | `src/codebase_lessons/code_analysis/` |
| Lesson script models, prompt & orchestration | Strict Pydantic v2 contracts (`LessonScriptDraft`, `LessonScript`, `Scene`, `WorkedExample`, `ClarificationTopic`, `VisualType`); rejects claimless analyses, unknown claim IDs, duplicate cues/labels and invalid visual types; attaches referenced `Claim` records for self-contained reload validation | `src/codebase_lessons/lesson_scripts/` |
| Publishing and feed | `create-course` and the offline `create-course-config` wizard validate file selections at a pinned commit. `create-course` and `build-course` publish immutable lessons by atomically replacing `current.json`. `serve-course` serves `/feed`, `/lessons/{lesson_id}`, `/position/{lesson_id}` and `/understood/{lesson_id}` | `course_config_cli.py`, `course_publishing/`, `learner_feed/`, `api.py` |
| Narration | Fish Audio requests, validated WAV files and a separate playback manifest for a script or published lesson | `lesson_audio/` |
| Lesson video | One Remotion composition for the browser and H.264/AAC export. The CLI validates the WAV durations and stages the selected assets before encoding. | `lesson_video.py`, `web/src/Lesson.tsx`, `web/src/VisualStep.tsx`, `web/src/StoryScenes.tsx`, `web/render.mjs` |
| Test suite | Deterministic unit and local-HTTP integration tests using temporary Git repositories and mock/fixed clients | `tests/` |

## Verified checks

- The [render smoke test](../scripts/smoke_render.py) renders two synthetic scenes and checks H.264/AAC, 1280×720 at 30 fps, stream durations, distinct scene frames and the 440 Hz / 660 Hz tone order. It rejects missing audio, silence, truncated output and reversed tones.

- Offline tests cover preset selection, cancellation, script reuse, changed formats and speech speed. Synthetic examples of all 11 scene types export at 720×1280 with `shorts` and 1280×720 with `microlearning`. The preview retains playback position across all six themes.
- The three published pilot lessons load with their original text. Script tests cover scoped tag validation, literal array indexes and clean reader output. Changing a delivery cue invalidates only the affected audio cache entry.
- A three-scene test with distinct tones covers code, table and formula playback, pause and seeking. The 9.7-second MP4 contains 291 frames at 30 fps and AAC audio. All three tone onsets fall within one frame of their scene boundaries.
- The CLI reports per-lesson analysis and script reuse, per-scene audio durations and MP4 export progress. The first four-scene GPU cost recording totals 84.85 seconds. Replaying the narration step with its saved clips reuses all four without a synthesis request.
- Offline narration tests cover model selection, credential redaction, invalid audio, interrupted synthesis and cache reuse. A browser check with two local WAV clips covered automatic scene changes, pause and seeking.

- The deterministic suite covers input/output path collisions, `.env` credential scoping, HTTP diagnostic redaction, `Retry-After` handling, prompt example validity and saved-script validation.
- The live script generated from the reviewed SUE analysis at `2de345663a9310e5c17af21deaa3b4403afa1912` contains four scenes and three clarification topics. Its worked example selects level 2, breaks at 4 and skips 8. The saved script reloads with the original claim and all six excerpts intact.
- A separate live analysis of the same revision produced ten cited claims. In the reviewed lesson, the three topics cite grouping and order (`C2`), repeats without successes (`C3`, `C6`) and an unset candidate (`C8`). The reviewed analysis distinguishes the first supplied point from the lowest concurrency produced by the caller.
- Replaying the pilot input through the pinned `operating_points()` and `capacity()` reproduces the lesson's outcome. The pilot check compares the saved English outcome with the result from SUE.
- All 12 [reference answers](../evaluation/reference-answers.json) match the pinned SUE functions on the [case inputs](../evaluation/case-inputs.json), four each for level assessment, capacity selection and GPU cost.
- Removing the error-rate threshold or the per-repeat success requirement changes the expected pass/fail results in separate level-assessment cases.
- The HTTP integration test reads all three lessons, retries reader actions, restarts the server process, and checks old and new readers across successful and failed rebuilds.
- Course builds read every selected Git snapshot before contacting the model and preserve literal paths. Publication checks an existing manifest against its immutable build. Server startup validates the active lesson scripts before opening the reader database.
- The [SUE pilot](../examples/sue-course.json) serves level assessment, capacity selection and GPU cost in that order. All three worked-example outcomes match the pinned SUE functions, and the scripts' embedded excerpts match their cited source ranges.

## Known gaps and follow-ups

- **Lesson playback (Step 09):** Align the highlighted value with the spoken phrase and check readability when seeking across scene boundaries.
- **Narration timing (Step 08):** Use one pronunciation for SUE across scenes. Scene boundaries use WAV durations. Within a scene the player estimates caption and visual timing from sentence lengths. If sentence and step counts differ, visual steps use equal intervals. Exact word timings remain unavailable.
- **Independent evaluation (Step 15):** Reserve fresh GPU cost cases for independent scoring after the two pilots. Extend the runner to level assessment and capacity for the full three-topic evaluation.
- **Token overhead in line encoding (`src/codebase_lessons/code_analysis/prompt.py`):** Sources are serialized as one JSON object per line (`{"line_number": n, "text": "..."}`), roughly doubling prompt token overhead on larger files.
- **Temp file lifetime (`src/codebase_lessons/cli.py`):** The temporary output file is opened before the network call to verify directory writability early; a hard process kill during generation can leave an empty temp file behind.
- **Test style consistency (`tests/test_model_schema.py`):** Uses `unittest.TestCase` while all other test files use plain `pytest` functions/fixtures.
