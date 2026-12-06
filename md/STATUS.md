# Project status

Updated: 2026-12-06. Tracks implemented behavior, verified checks, known gaps and the next step. See [ROADMAP.md](ROADMAP.md) for milestones and architecture, and [CONTEXT.md](CONTEXT.md) for product and experiment framing.

## Current milestone

- **Milestone 1 (Source code analysis):** Implemented and verified locally with deterministic tests. Analysis prompt generalized beyond the SUE pilot and HTTP/refusal error reporting hardened.
- **Milestone 2 (Lesson script generation):** Complete. The CLI generates a self-contained lesson from a reviewed analysis. The SUE capacity pilot passed the live script check. The 12 held-out scoring cases are frozen in [evaluation/](../evaluation/).
- **Next up:** Build course publishing and the feed API in Milestone 3.

## Implemented components

| Area | Source-backed state | Main sources |
| --- | --- | --- |
| CLI | `analyze-code` and `write-lesson-script` subcommands sharing `--base-url`/`OPENAI_BASE_URL`, `--model`/`OPENAI_MODEL`, optional `OPENAI_API_KEY`, pre-generation destination checks and atomic temp-file writes | `src/codebase_lessons/cli.py` |
| Model client | OpenAI-compatible Chat Completions client over `urllib`; disables redirects to protect Bearer tokens; strips unsupported strict JSON Schema length/bound keywords (`min*`/`max*`); surfaces concise HTTP error bodies and structured-output `refusal` reasons | `src/codebase_lessons/model_client.py` |
| Git snapshot reader | Reads selected repo-relative POSIX files directly from Git's object database at a full SHA-1/SHA-256 commit ID; strips inherited Git repo env vars; rejects non-commits, duplicates, path traversal, symlinks/non-regular files, binary NUL bytes and non-UTF-8 | `src/codebase_lessons/code_analysis/snapshot.py` |
| Analysis models, prompt & orchestration | Strict Pydantic v2 contracts (`AnalysisDraft`, `CodeAnalysis`, `Claim`, `Citation`, `Excerpt`); general-purpose data-flow prompt; resolves citation ranges into exact excerpts and validates line counts, unique IDs and file membership | `src/codebase_lessons/code_analysis/` |
| Lesson script models, prompt & orchestration | Strict Pydantic v2 contracts (`LessonScriptDraft`, `LessonScript`, `Scene`, `WorkedExample`, `ClarificationTopic`, `VisualType`); rejects claimless analyses, unknown claim IDs, duplicate cues/labels and invalid visual types; attaches referenced `Claim` records for self-contained reload validation | `src/codebase_lessons/lesson_scripts/` |
| Test suite | Deterministic unit and local-HTTP CLI tests using temporary Git repositories and mock/fixed clients | `tests/` |

## Verified checks

- The deterministic suite covers input/output path collisions, HTTP diagnostic redaction, prompt example validity and saved-script validation.
- The live script generated from the reviewed SUE analysis at `2de345663a9310e5c17af21deaa3b4403afa1912` contains four scenes and three clarification topics. Its worked example selects level 2, breaks at 4 and skips 8. The saved script reloads with the original claim and all six excerpts intact.
- A separate live analysis of the same revision produced ten cited claims. In the reviewed lesson, the three topics cite grouping and order (`C2`), repeats without successes (`C3`, `C6`) and an unset candidate (`C8`). The reviewed analysis distinguishes the first supplied point from the lowest concurrency produced by the caller.
- Replaying the pilot input through the pinned `operating_points()` and `capacity()` reproduces the lesson's outcome. The pilot check compares the saved English outcome with the result from SUE.
- All 12 [reference answers](../evaluation/reference-answers.json) match the pinned SUE functions on the [case inputs](../evaluation/case-inputs.json), four each for level assessment, capacity selection and GPU cost.
- Removing the error-rate threshold or the per-repeat success requirement changes the expected pass/fail results in separate level-assessment cases.
- No live LLM calls, pilot course builds, HTTP API servers, browser checks or Fish Audio synthesis runs are executed by the default test suite.

## Known gaps and follow-ups

- **Reconstruction benchmark:** Milestone 4c scores the frozen lessons and baselines on the held-out cases.
- **Token overhead in line encoding (`src/codebase_lessons/code_analysis/prompt.py`):** Sources are serialized as one JSON object per line (`{"line_number": n, "text": "..."}`), roughly doubling prompt token overhead on larger files.
- **Retries (`src/codebase_lessons/model_client.py`):** No automatic retries on transient `429`/`5xx` yet; add bounded backoff when batch course builds start in Milestone 3.
- **Temp file lifetime (`src/codebase_lessons/cli.py`):** The temporary output file is opened before the network call to verify directory writability early; a hard process kill during generation can leave an empty temp file behind.
- **Test style consistency (`tests/test_model_schema.py`):** Uses `unittest.TestCase` while all other test files use plain `pytest` functions/fixtures.
- **Milestone 6 cue timing:** Forced alignment vs per-utterance synthesis strategy for measuring cue boundaries still needs a concrete technical choice when starting Milestone 6.
