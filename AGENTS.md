# Agent Guide

## Scope and mission

These rules apply to the whole repository. Codebase Lessons turns author-selected
source files at a pinned Git revision into verified, adaptive lessons. The system
proves factual code grounding and text-mode teaching before adding voice synthesis
and animated playback.

## Documentation workflow

- At the start of a work session, read [status](md/STATUS.md) and
  [roadmap](md/ROADMAP.md) before substantial planning or coding; do not reread
  them before every message.
- Read [context](md/CONTEXT.md) and [decisions](md/DECISIONS.md) when working on
  product behavior, prompts, UI, narration or evaluation.
- Before complex multi-step work, create or update a focused plan in `md/plans/`
  with the objective, steps, acceptance criteria and verification approach; skip
  formal plans for small changes.
- After substantial verified work, update [status](md/STATUS.md) with verified
  results, remaining gaps and the next logical step. Update
  [roadmap](md/ROADMAP.md) only when milestones or architecture boundaries change,
  and [decisions](md/DECISIONS.md) when a significant design choice is made.
- Keep root [README.md](README.md) focused on purpose, navigation and basic setup.
  Do not put personal gateways, private local paths, OS-specific shells or
  exhaustively duplicated CLI flags in the root README.
- Put changing progress, environment notes and experiment details in `md/`, not
  here; never mark unverified work complete.

## Communication and implementation

- Answer concisely and directly, without filler or unsolicited rewrites; explain
  unfamiliar terms briefly when replying in Russian.
- Follow existing package layout, strict Pydantic contracts, formatting and
  `pytest` conventions.
- Prefer small focused changes and reuse existing modules and schemas. Explain
  new dependencies or architectural changes before introducing them.
- Keep package boundaries explicit (`code_analysis`, `lesson_scripts`,
  `course_publishing`, `learner_feed`, `lesson_audio`). Keep each LLM prompt next
  to the code that validates its output.
- Keep provider URLs, model names and credentials in configuration or environment
  variables, never hardcoded in source files or documentation.
- Keep prompts general-purpose; do not encode answers or logic specific to a
  single pilot repository or function into shared prompts.
- Validate boundary inputs and report actionable errors without exposing secrets.
- Keep code comments and repository documentation in English.

## Research and evaluation integrity

- Separate source-backed claims, generated teaching scripts, assumptions and
  unverified behavior. Every substantive claim must trace to valid line ranges in
  pinned Git blobs.
- Keep held-out reference cases (`evaluation/`) strictly outside generator
  prompts, fixtures and runtime code.
- Once a held-out failure guides a prompt or script revision, move that case to
  regression checks and score the revised output on fresh held-out cases.
- Do not claim lesson accuracy, voice quality, timing sync or UI behavior without
  real verification; record provenance for reference audio and generated artifacts.

## Verification and review

- Add focused deterministic tests using temporary Git repositories and fake or
  local mock clients; keep paid LLM calls and local GPU/TTS runs outside the
  default `pytest` suite.
- Cover boundary inputs, schema validation, citation bounds, error paths and
  atomicity of saved artifacts.
- Run `pytest` before claiming completion and report failures or unverified
  runtime, browser, API or audio paths honestly.
- In reviews, focus on concrete bugs, contract mismatches, edge cases and
  unnecessary complexity, citing exact files and functions.

## Safety and Git

- Preserve unrelated local changes. Never commit, push, rewrite history or stage
  unrelated files without explicit authorization.
- Keep requested commit messages short and clear, in simple English.
- Never edit or commit `.env`, API keys, personal gateway URLs, local model
  weights, caches or generated media/analysis artifacts unless explicitly required.
- Do not invoke paid model APIs, download large weights or run long local GPU
  jobs without explicit approval.
