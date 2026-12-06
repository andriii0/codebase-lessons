# Project status

Updated: 2026-12-06. Tracks implemented behavior, verified checks, known gaps and the next step. See [ROADMAP.md](ROADMAP.md) for milestones and architecture, and [CONTEXT.md](CONTEXT.md) for product and experiment framing.

## Current milestone

- **Milestone 1 (Source code analysis):** Implemented and verified locally with deterministic tests. Provider configuration cleanup completed (no hardcoded gateway defaults in the CLI).
- **Next up — Milestone 2 (Lesson script generation):** Freeze the 12 held-out reference cases in `evaluation/`, then implement `lesson_scripts/` and `codebase-lessons write-lesson-script`.

## Implemented components

| Area | Source-backed state | Main sources |
| --- | --- | --- |
| CLI | `codebase-lessons analyze-code` subcommand; reads provider config from `--base-url`/`OPENAI_BASE_URL`, `--model`/`OPENAI_MODEL` and optional `OPENAI_API_KEY`; validates destination path before calling the model; writes output atomically via temp file + replace | `src/codebase_lessons/cli.py` |
| Model client | OpenAI-compatible Chat Completions client over `urllib`; disables HTTP redirects to protect Bearer tokens; supports `json_schema` (strict, stripping unsupported value-constraint keywords on the wire) and `json_object`; enforces `finish_reason == "stop"` | `src/codebase_lessons/model_client.py` |
| Git snapshot reader | Reads selected repo-relative POSIX files directly from Git's object database at a full SHA-1/SHA-256 commit ID; strips inherited Git repo env vars; rejects non-commits, duplicates, path traversal, symlinks/non-regular files, binary NUL bytes and non-UTF-8 | `src/codebase_lessons/code_analysis/snapshot.py` |
| Analysis models & orchestration | Strict Pydantic v2 contracts (`AnalysisDraft`, `CodeAnalysis`, `Claim`, `Citation`, `Excerpt`); resolves citation ranges into exact excerpts; validates line counts, unique claim IDs, selected-file membership and non-empty claims-or-open-questions | `src/codebase_lessons/code_analysis/models.py`, `src/codebase_lessons/code_analysis/__init__.py` |
| Analysis prompt | Builds system + JSON user messages with 1-based line numbers separated from source text to limit prompt injection | `src/codebase_lessons/code_analysis/prompt.py` |
| Test suite | Deterministic unit and local-HTTP CLI tests using temporary Git repositories and mock/fixed clients | `tests/` |

## Verified checks

- **2026-12-06:** `pytest` passed (`52 passed`) after removing hardcoded gateway defaults from `cli.py` and adding env-requirement tests.
- No live LLM calls, pilot course builds, HTTP API servers, browser checks or Fish Audio synthesis runs are executed by the default test suite.

## Known gaps and follow-ups

- **Prompt overfitting (`src/codebase_lessons/code_analysis/prompt.py`):** The user `task` instruction currently encodes decision-procedure guidance tailored closely to SUE's `operating_points`/`capacity` flow. Generalize it before running Milestone 2/3 across all three pilot topics and other codebases.
- **Token overhead in line encoding (`src/codebase_lessons/code_analysis/prompt.py`):** Sources are serialized as one JSON object per line (`{"line_number": n, "text": "..."}`), roughly doubling prompt token overhead on larger files. Consider a more compact line-numbered encoding before scaling to multi-file lessons.
- **Error diagnostics (`src/codebase_lessons/model_client.py`):** `HTTPError` currently drops the provider's JSON error body, and structured-output `refusal` fields are surfaced only as `"Model returned no answer."`. Surface concise error details (without leaking auth headers) and add bounded retries for transient `429`/`5xx` once batch course builds begin in Milestone 3.
- **Temp file lifetime (`src/codebase_lessons/cli.py`):** The temporary output file is opened before the network call to verify directory writability early; a hard process kill during generation can leave an empty temp file behind.
- **Test style consistency (`tests/test_model_schema.py`):** Uses `unittest.TestCase` while all other test files use plain `pytest` functions/fixtures.
- **Milestone 6 cue timing:** Forced alignment vs per-utterance synthesis strategy for measuring cue boundaries still needs a concrete technical choice when starting Milestone 6.
