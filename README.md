# Codebase Lessons

Codebase Lessons turns selected files from a pinned Git commit into short, adaptive, TikTok-style lessons. Built for short attention spans. Instead of slogging through dense docs or raw source files, you scroll through a feed of bite-sized, source-backed explainers and tap for quick clarifications when something doesn't click.

`analyze-code` answers a question and attaches excerpts from the selected Git revision. `write-lesson-script` turns a reviewed analysis into scenes, a worked example and clarification topics. `build-course` publishes a sequence of lessons and `serve-course` serves them with persistent reader progress.

## Documentation

Project documents live in [`md/`](md/):

- [Context](md/CONTEXT.md) — product design, pilot scope, narration direction and evaluation methodology.
- [Roadmap](md/ROADMAP.md) — technical milestones, package layout and component boundaries.
- [Status](md/STATUS.md) — current implementation state, verified checks and known gaps.
- [Decisions](md/DECISIONS.md) — dated architecture and design decisions.

Repository rules for coding agents are in [`AGENTS.md`](AGENTS.md).

## Setup

Requires Git and Python 3.12 or later.

```bash
python -m venv .venv
# Activate the virtual environment, then install the package and test dependencies:
python -m pip install -e ".[test]"
```

## Usage

Copy [`.env.example`](.env.example) to `.env` in the directory where you run the CLI. Fill in the settings for your OpenAI-compatible Chat Completions endpoint. Shell environment variables override the file, and `--base-url` and `--model` override both for a single command.

- `OPENAI_BASE_URL` — API base URL (for example, `https://api.openai.com/v1` or a local server)
- `OPENAI_MODEL` — model identifier
- `OPENAI_API_KEY` — API key (optional for local servers that do not require auth)

The CLI uses a key from `.env` only when the scheme, hostname and effective port match the base URL in that file. A key set in the shell applies to the selected endpoint, including a one-off `--base-url` override.

Run `analyze-code` against a local Git repository and a full commit ID:

```bash
codebase-lessons analyze-code \
  --repo /path/to/repo \
  --revision <full-commit-sha> \
  --question "How does X work?" \
  --files src/module.py
```

The command reads directly from Git's object database (ignoring uncommitted changes), validates every citation range against the pinned files, and writes the result to `code-analysis.json` (override with `--output`).

Turn a reviewed analysis into a structured lesson script (`lesson-script.json`):

```bash
codebase-lessons write-lesson-script --analysis code-analysis.json
```

The CLI checks citation ranges during analysis and claim references during script generation. Before publishing a lesson, compare its explanation with the excerpts and run or trace the worked example on the pinned source.

Run `codebase-lessons <command> --help` for all options.

Generation commands report progress on standard error. Redirect standard output to capture the result path or publication summary. The terminal shows output locations and suggests the next command after a successful step. For narration, `Generated` counts scenes sent to Fish Audio and `Cached` counts scenes served from validated WAV files. Durations use minutes, seconds and hundredths of a second.

### Choose a lesson format

Run `codebase-lessons presets` to list the four formats offline. All four use English narration. Durations are writing targets. The final timeline follows the recorded speech.

| Preset | Target | Layout | Speech speed | Theme | Teaching style |
| --- | --- | --- | --- | --- | --- |
| `microlearning` (default) | 60-120 s | 16:9 | 1.25x | paper | One decision and a worked example |
| `shorts` | 30-60 s | 9:16 | 1.50x | playful | A prediction, the key step and one takeaway |
| `beginner` | 120-180 s | 16:9 | 1.00x | pastel | Definitions and a guided walkthrough |
| `deep-dive` | 180-300 s | 16:9 | 1.15x | neon | Decision points, edge cases and limits |

```bash
codebase-lessons write-lesson-script --analysis code-analysis.json --preset shorts
codebase-lessons build-course course.json --preset beginner
```

The course wizard saves one `preset` for all lessons. A `build-course --preset` override applies to that build only. Earlier files without a preset use `microlearning`. New scripts use format version 2. Speech speed comes from the preset. Older scripts keep their original speeds and graphite theme so matching recordings remain reusable.

### Publish and read a course

With the model configured, create a course and generate the lesson scripts in one command.

```bash
codebase-lessons create-course --repo /path/to/repo
```

Enter the title, then each lesson's question, source paths (one per line) and optional learning objective. Press Enter at the next question, then choose a format by number or name. Enter accepts the default. Pass `--preset` to skip the format prompt. The wizard assigns lesson IDs in order and pins the repository's current commit. Use `--revision` to choose another commit, branch or tag. The wizard saves a new `course.json`, then analyzes the code, writes the scripts and publishes the course in `build/course`. Narration and video export are separate steps.

Use `--config` for another config file and `--output` for another publishing directory. The wizard never overwrites an existing config. To retry a failed build or rebuild an existing course, run `codebase-lessons build-course course.json`. To save a config offline without generating lessons, use `create-course-config --repo /path/to/repo`.

The [SUE pilot configuration](examples/sue-course.json) specifies the source revision, questions and lesson order. Its `repo` path is relative to the configuration file and assumes a sibling checkout named `sue-ai-infra`.

```bash
codebase-lessons build-course examples/sue-course.json --output build/course
codebase-lessons serve-course build/course
```

Open `http://127.0.0.1:8000/docs` to try the API. Start with `GET /feed` and retain the reader cookie. The response includes the ordered lesson IDs, current lesson and understood lessons. Read a script with `GET /lessons/{lesson_id}`. Use `PUT /position/{lesson_id}` to move and `PUT /understood/{lesson_id}` to mark a lesson understood. Repeating either update is safe.

Each build checks the previous published version in the output directory. With matching inputs and valid files, it reuses both analysis and script. Changing only the preset regenerates the script. Earlier builds without `generation.json` require a new analysis on the first rebuild. Use `--fresh` to regenerate everything or `write-lesson-script --analysis` to work directly from a reviewed analysis.

Serving a built course requires only the published directory. Keep its `builds/` directory, `current.json` and `readers.sqlite3` together to preserve existing readers and their progress.

### Narrate, preview and export a lesson

Set `FISH_API_KEY` and `FISH_VOICE_ID` in the repository root `.env` using [.env.example](.env.example). Copy the voice ID from the Fish Audio library. Shell variables take precedence. Leave `FISH_MODEL` unset for the free default. A paid model incurs usage charges. Only the Python command contacts Fish Audio.

```bash
codebase-lessons narrate --text "Hello from the course." --out speech.wav
codebase-lessons narrate --file passage.txt --out passage.wav
```

For a published lesson, run the following from the repository root with Node.js 22.12+ and npm installed.

```bash
codebase-lessons narrate --lesson gpu-cost
npm --prefix web ci
npm --prefix web run dev
```

Open the URL printed by Vite. The preview plays the latest completed lesson with captions. Scenes can pose a question, introduce context, reveal a prediction, highlight a number, trace data or calls, compare outcomes, show code, a table or a formula, and summarize the answer. Use `--script lesson-script.json` for a standalone script. Both lesson modes reuse WAV files in `web/public/narration/` and replace `playback.json` when all scenes are ready. Reload the preview after switching lessons. Vite serves this directory and includes all cached takes in a web build. The manifest contains the cited excerpts for code scenes.

Use **Preview theme** to compare `paper`, `playful`, `pastel`, `neon`, `graphite` and `minimal` without changing the saved lesson. Export reads `theme` from `playback.json`. To export another palette, set `theme` in a copy beside the WAV files and pass the copy to `render --playback`.

Export the same composition from the project root without running the preview server.

```bash
codebase-lessons render --output build/gpu-cost.mp4
```

The default input is `web/public/narration/playback.json`. To keep lessons separate, use `narrate --lesson gpu-cost --output build/gpu-cost` and pass `--playback build/gpu-cost/playback.json` to `render`. Keep the referenced WAV files beside the manifest. For an older audio-only manifest, rerun `narrate` with the original settings and output directory to reuse matching recordings.

Remotion downloads its headless browser on first export unless `--browser-executable` points to a compatible local Chromium executable. Rendering uses local audio and outputs H.264 video at 30 fps with AAC audio. The frame is 720×1280 for `shorts` and 1280×720 for the other formats. A failed export preserves an existing MP4.

## Tests

With the test dependencies installed and `npm --prefix web ci` complete, run the four [CI checks](.github/workflows/ci.yml) from the project root.

```bash
ruff check src tests evaluation scripts
python -m pytest --cov --cov-report=term-missing --cov-report=html:build/coverage
npm --prefix web test
npm --prefix web run build
python scripts/smoke_render.py
```

The Python tests use temporary repositories and a local mock HTTP server. The coverage check includes branches in the application and evaluation code and requires 85% overall. Open `build/coverage/index.html` to inspect missed lines and branches.

The separate [render check](scripts/smoke_render.py) generates two synthetic tones and runs the CLI export. It uses Remotion's browser and media tools. The first export may download Chromium. No course, API keys or live generation are needed. The verified video is `build/smoke/lesson.mp4`.

GitHub Actions retains the `python-coverage` HTML report and `remotion-smoke` MP4 as downloadable artifacts for 14 days.
