# Codebase Lessons

Codebase Lessons turns questions about a Git repository into short video lessons. You choose the files and ask a question. The CLI generates a script with source excerpts, a worked example and follow-up topics. Fish Audio provides narration. Remotion previews the lesson in a browser and exports it as an MP4.

## Planned features

The [roadmap](md/ROADMAP.md) includes a TikTok-style course feed with one lesson playing at a time, saved progress and on-demand explanations. Learners will be able to pick a follow-up topic or use **Break this down** for a simpler walkthrough. The course wizard will suggest topics, questions and source files for you to select by number.

Today the browser player previews one narrated lesson. The local API already serves course scripts and saves reader progress.

## Setup

Run these commands from the project root. Install Git and Python 3.12+ first. Preview and export also require Node.js 22.12+ and npm.

```bash
python -m venv .venv
# Activate .venv in your shell before continuing.
python -m pip install -e ".[test]"
npm --prefix web ci
```

Copy [.env.example](.env.example) to `.env` in the project root.

| Step | Settings |
| --- | --- |
| Generate scripts | Set `OPENAI_BASE_URL` and `OPENAI_MODEL` for an OpenAI-compatible Chat Completions endpoint. Set `OPENAI_API_KEY` if it requires authentication. |
| Generate audio | Set `FISH_API_KEY` and `FISH_VOICE_ID`. Copy the voice ID from the Fish Audio library. Leave `FISH_MODEL` unset for the free default. |

The selected source files go to the configured model endpoint. Fish Audio receives the narration text. Check the material before using a hosted service.

## Create a course

```bash
codebase-lessons create-course --repo /path/to/repo
```

Enter a title, a question and one or more paths relative to the repository root. Add an optional learning objective. Press Enter at the next question to finish, then choose a format. Run `codebase-lessons presets` to see all four formats.

The wizard saves `course.json` with the current commit and publishes scripts under `build/course`. Use `--revision` to select a different commit, branch or tag. Uncommitted edits are excluded. To retry or rebuild from the saved configuration, run `codebase-lessons build-course course.json`.

## Make the first video

Check the script and worked example against the cited source. Then run the following for the first lesson created by the wizard.

```bash
codebase-lessons narrate --lesson lesson-1
codebase-lessons render --output build/lesson-1.mp4
```

To preview the lesson and try other themes without changing the export, run `npm --prefix web run dev` and open the URL printed by Vite. Export works without the preview server. Remotion may download Chromium on the first export.

Vite serves `web/public/narration/` and copies it into web builds. This includes cached recordings and the source excerpts in `playback.json`.

## Other commands

- `create-course-config --repo /path/to/repo` saves a configuration offline.
- `codebase-lessons serve-course build/course` starts the [local API](http://127.0.0.1:8000/docs). Call `GET /feed` first to start a reader session.
- `codebase-lessons --help` lists the commands, including `analyze-code` and `write-lesson-script` for individual steps.

## Tests

```bash
ruff check src tests evaluation scripts
python -m pytest --cov --cov-report=term-missing --cov-report=html:build/coverage
npm --prefix web test
npm --prefix web run build
python scripts/smoke_render.py
```

The [CI checks](md/software-quality-ci.md) use synthetic inputs and require no API keys. Find the coverage report at `build/coverage/index.html` and the test video at `build/smoke/lesson.mp4`.

## Documentation

[Project context](md/CONTEXT.md) · [Current status](md/STATUS.md) · [Roadmap](md/ROADMAP.md) · [Architecture decisions](md/DECISIONS.md) · [Agent guide](AGENTS.md)
