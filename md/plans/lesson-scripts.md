# Milestone 2: Lesson script generation

## Objective

Implement the `lesson_scripts` package and `codebase-lessons write-lesson-script` CLI command so a reviewed `code-analysis.json` can be turned into a validated, source-grounded `lesson-script.json` with bite-sized scenes, a worked example and 2–3 clarification topics. Before building `lesson_scripts`, fix two Milestone 1 gaps (`model_client.py` error diagnostics and `code_analysis/prompt.py` generalization).

Keep the 12 held-out SUE cases in `evaluation/`, separate from generator inputs. Freeze them after the working script prototype and before scoring.

## Steps

1. **Harden `model_client.py` and generalize `code_analysis/prompt.py`.**
   - Surface concise HTTP error response details and structured-output `refusal` reasons without leaking credentials.
   - Strip `maxLength`, `maximum` and `maxItems` alongside `minLength`, `minimum` and `minItems` in `_transport_schema`.
   - Replace SUE-specific decision-procedure wording in `code_analysis/prompt.py` with general-purpose code analysis guidance.
2. **Implement `src/codebase_lessons/lesson_scripts/`.**
   - `models.py`: `LessonScriptDraft` checks the structure of the model response. `LessonScript` also checks unique IDs, scene cues, topic labels and claim references, both at generation time and on reload.
   - `prompt.py`: general-purpose prompt producing concise, scroll-paced scenes grounded strictly in the supplied claims and excerpts.
   - `__init__.py`: `write_lesson_script(analysis, client, objective=None)` rejecting claimless analyses, resolving stable scene/topic IDs, validating every claim reference and attaching the cited `Claim` records.
3. **Add `write-lesson-script` to `src/codebase_lessons/cli.py`.**
   - Share provider-arg parsing and atomic JSON output writing between `analyze-code` and `write-lesson-script`.
   - Load and validate `--analysis` (`CodeAnalysis`) before calling the model; default `--objective` to `analysis.question`; write `lesson-script.json` (overridable via `--output`).
4. **Add deterministic tests and update docs.**
   - Cover HTTP error bodies, `refusal` handling and extended schema stripping in `tests/test_model_schema.py`.
   - Cover `lesson_scripts` schema validation, reload validation, unknown claim rejection, duplicate labels/cues, claimless analysis rejection, prompt isolation and CLI end-to-end flow over a local mock HTTP server.
   - Run `pytest` and update `md/STATUS.md` and `md/DECISIONS.md`.
5. **Freeze the SUE reference cases.** Store prediction inputs separately from scorer answers. Verify the four cases for each pilot topic against the pinned SUE functions.

## Acceptance criteria

- `codebase-lessons write-lesson-script --analysis <path>` validates the input analysis, rejects output paths pointing to that same file before calling the model, and atomically saves the scenes, worked example, 2–3 clarification topics and cited claims.
- Unknown claim IDs, duplicate scene cues, duplicate topic labels, invalid visual types or claimless analyses fail with actionable errors.
- HTTP errors show the status and recognized JSON message fields. Diagnostics redact the configured API key before truncation.
- The capacity pilot explains which level is selected for 2 (pass), 4 (fail) and 8 (pass), with the stopping condition grounded in cited source lines.
- Before publishing the pilot, replay its worked example on pinned SUE code and compare the trace and outcome with the lesson. Check each topic's claims in isolation, including any input conditions supplied by callers.
- The level-assessment scoring cases must distinguish exceeding the allowed error rate from a repeat with no successful requests. Each rule needs a level that would pass if only that rule were dropped.
- All deterministic tests pass under `pytest` without external network access.
