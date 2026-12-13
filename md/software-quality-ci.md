# Continuous integration

The [GitHub Actions workflow](../.github/workflows/ci.yml) runs four independent jobs on pushes and pull requests. Each job runs on Ubuntu and reports its own result. The jobs can run in parallel, so a failed check in one job does not block the others.

## Checks

| Job | What runs | What it catches |
| --- | --- | --- |
| Python quality | Python 3.12 compiles the application, tests, evaluation code and scripts. Ruff checks the same files. | Syntax errors, undefined names, unused imports and common mistakes such as pairing lists without specifying how to handle different lengths. |
| Python tests and coverage | pytest runs unit and integration tests against temporary repositories and a local mock HTTP server. pytest-cov measures statement and branch coverage. | Changes that break the CLI, lesson generation, course publishing or API. The job also fails if overall coverage drops below **85%** across the application and evaluation code. |
| Web tests and build | Node.js 22 runs the [timeline tests](../web/tests/timeline.test.mjs). TypeScript checks types and Vite builds the player. | Incorrect scene boundaries, caption timing and playback behavior, type errors and build failures. |
| Remotion MP4 smoke test | The [render script](../scripts/smoke_render.py) exports a four-second lesson through the CLI and inspects the MP4. | Renderer startup failures, missing or truncated tracks, incorrect audio order and missing scene changes. |

The [Python export tests](../tests/test_lesson_video.py) simulate the renderer to check file handling and recovery after a failed export. The separate smoke test runs the actual renderer so CI also checks the integration between the CLI, Remotion, Chromium and the media tools.

## MP4 verification

The script generates two WAV files and a playback manifest in a temporary directory. Each scene lasts two seconds. The first plays a 440 Hz tone and the second plays a 660 Hz tone. This requires no saved course, API credentials or calls to speech and language models.

- `ffprobe` checks for H.264 video at 1280×720 and 30 fps, plus AAC audio. Both tracks must be within one frame of four seconds.
- FFmpeg decodes the audio. The test checks volume and frequency in the middle of each scene to detect silence and reversed tones.
- FFmpeg extracts one frame from the middle of each scene. The test fails if the central image areas are identical.

The [renderer](../web/render.mjs) limits parallel workers to the smaller of three and the CPU count available to Node.js. This allows export on two-core runners.

## Reports and artifacts

GitHub Actions keeps two downloadable artifacts for 14 days. The [local test commands](../README.md#tests) produce the same files.

| Artifact | Contents | Local path |
| --- | --- | --- |
| `python-coverage` | HTML report showing missed lines and branches by file. The job attempts to upload it even when tests fail. | `build/coverage/index.html` |
| `remotion-smoke` | The MP4 after all media checks pass. | `build/smoke/lesson.mp4` |

## Run results

The [successful run](https://github.com/andriii0/codebase-lessons/actions/runs/49141210719) passed all four jobs. It recorded 169 passing Python tests, one Windows-only skip, **92.75%** Python coverage and nine passing web tests. The [earlier run](https://github.com/andriii0/codebase-lessons/actions/runs/49140995115) failed the export check because it requested three workers on a two-core runner. The [renderer fix](https://github.com/andriii0/codebase-lessons/commit/01d24ca458fe87f8ebafeacfd1fbd2dc48867538) added the CPU limit.
