# Project status

The CLI can publish a course from a Git repository, narrate a selected lesson and export it as MP4. The browser player previews one lesson. The course feed UI and on-demand explanations are still planned.

## Current implementation

| Area | Behavior |
| --- | --- |
| [Course creation](../src/codebase_lessons/cli.py) | `create-course` saves `course.json` and publishes a build. `build-course` reuses the saved configuration and matching analysis. A [preset](CONTEXT.md#current-workflow) sets the teaching style, speech speed, layout and theme. |
| [Analysis](../src/codebase_lessons/code_analysis/) | Reads selected files at a fixed commit. Each claim links to source lines. The analyzer records questions the files leave open. |
| [Scripts](../src/codebase_lessons/lesson_scripts/) | Each script includes scenes, cited claims, a worked example and follow-up topics. If only the number of visible labels is wrong, the writer gets one attempt to correct those labels. |
| [Reader API](../src/codebase_lessons/api.py) | `GET /feed` starts or resumes a reader session. `GET /lessons/{lesson_id}` returns a script. `PUT /position/{lesson_id}` and `PUT /understood/{lesson_id}` save progress in SQLite for that reader’s course build. |
| [Narration](../src/codebase_lessons/lesson_audio/) | Fish Audio generates one WAV per scene. Matching recordings are reused. `playback.json` contains the measured scene timings, captions and visual content. |
| [Video](../web/src/Lesson.tsx) | Preview and H.264/AAC export share 11 scene types, captions and six themes. Switching themes in the preview leaves the export unchanged. |

## SUE pilot

The [pilot course](../examples/sue-course.json) covers level assessment, capacity selection and GPU cost. The three worked examples and the 12 [reference answers](../evaluation/reference-answers.json) match the pinned SUE functions.

The [first video](first-generation-results.md) covers capacity and two cost calculations. The [current demo](second-generation-results.md) explains the cost of one million output tokens in 39.81 seconds.

The [GPU reconstruction benchmark](software-quality-gpu-reconstruction.md) recorded 3/12 matches for the first lesson and 12/12 for the second. Both controls scored 10/12 in the second experiment. The reviewer changed between experiments. Human understanding remains unmeasured.

## Automated checks

Four independent [CI jobs](software-quality-ci.md) run Ruff, Python tests with an 85% coverage threshold, web tests and build, and a Remotion export check. GitHub Actions retains the HTML coverage report and the verified MP4 for 14 days.

## Open work

- **Lesson content.** Show where the estimate appears in SUE’s benchmark report and how to use it. Compare full-screen designs, voices and pacing separately before producing the full course.
- **Timing.** Use a consistent pronunciation of SUE. Check highlights during playback and after seeking. Within a scene, timing depends on sentence lengths. When sentence and step counts differ, visual steps use equal intervals.
- **Evaluation.** Separate arithmetic from input parsing on fresh GPU cases. Extend scoring to level assessment and capacity selection. The [roadmap](ROADMAP.md) also covers executable reconstruction, Vox-style animation and a later split-screen experiment.
- **Maintenance.** Per-line JSON in `code_analysis/prompt.py` increases prompt size. A hard stop during generation can leave an empty temporary file in the output directory. `tests/test_model_schema.py` still uses `unittest.TestCase` alongside the pytest suite.
