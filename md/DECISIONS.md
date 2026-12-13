# Architecture decisions

## Read source files from a fixed Git commit

The [snapshot reader](../src/codebase_lessons/code_analysis/snapshot.py) resolves a revision to a full commit ID and reads the selected files with `git ls-tree` and `git cat-file`. It clears inherited Git variables that could redirect the lookup to another repository. Uncommitted edits cannot change the lines behind a citation.

## Separate analysis from script writing

The analyzer returns claims, citation ranges and open questions. Python checks the paths and ranges against the snapshot and copies the cited lines into `CodeAnalysis`. The writer uses that analysis to construct scenes, a worked example and follow-up topics. These checks establish where a claim points. Assessing whether the passage supports the claim still requires review.

Each `LessonScript` embeds its referenced claims and excerpts. The publisher and reader API can validate every claim ID when loading the script without reopening the repository or joining a separate analysis file.

## Configure the model endpoint explicitly

The [CLI](../src/codebase_lessons/cli.py) requires a base URL and model. Command-line options take precedence over shell variables, which take precedence over `.env`. A key from `.env` applies only when the selected endpoint matches the configured scheme, host and effective port. A shell key applies to the selected endpoint even after a URL override. The client disables redirects to avoid forwarding credentials.

Some structured-output servers reject length, item-count and numeric bounds. The [model client](../src/codebase_lessons/model_client.py) removes those constraints from the schema it sends. Pydantic enforces them on responses and saved files.

## Carry one preset through production

The script records the [course format](CONTEXT.md#current-workflow) so speech speed, theme and layout follow the writing instructions. An omitted preset defaults to `microlearning`. Unversioned scripts and version 1 retain the original speech rates and graphite theme for compatibility with existing recordings. Version 2 uses the current preset values.

The publisher checks request and file hashes in `generation.json` and validates saved outputs before reuse. Changing only the preset requires a new script. The same source snapshot and question can reuse the previous analysis.

## Pin readers to a published build

The [publisher](../src/codebase_lessons/course_publishing/) writes each build to a separate directory and replaces `current.json` only after publication succeeds. New readers start on that build. SQLite associates each reader cookie with a build ID, position and understood lessons. Retaining older builds lets readers resume even if the course author removes or reorders lessons.

## Generate narration through the Fish Audio API

The hosted library supports voice selection without local model weights or a GPU runtime. Python sends the voice ID, model and narration text. Credentials stay in the authoring environment.

The [speech guide](../src/codebase_lessons/lesson_scripts/fish-audio-scriptwriter/references/narration.md) defines delivery cues in scene narration. The transcript removes those cues and preserves spoken words and literal code indexes. Speech and captions share one script.

The [audio generator](../src/codebase_lessons/lesson_audio/) caches WAV files by model and synthesis request, including speed. It measures each recording from its sample count and sample rate. Publishing `playback.json` only after all scenes are ready keeps the previous lesson playable during retries.

## Use Remotion for narrated lessons

The [Remotion Player](https://www.remotion.dev/docs/player) and MP4 renderer use the same React composition. The player can preview the lesson without encoding a video. [HyperFrames](https://github.com/heygen-com/hyperframes) also supports HTML compositions and export. Its [player](https://hyperframes.heygen.com/packages/player) uses an iframe. Remotion lets the application pass typed lesson data directly to React components. This choice adds a React dependency and makes [Remotion’s license](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) relevant to distribution.

The playback manifest pairs each recording with its visible values and cited code. Rebuilding the course cannot silently change the example behind a recorded scene. The [composition](../web/src/Lesson.tsx) derives captions, highlights and calculation steps from the current frame so seeking restores the same visual state. Preview theme changes stay in the browser.

The [export command](../src/codebase_lessons/lesson_video.py) checks WAV durations and stages only the selected recordings. The [renderer](../web/render.mjs) uses at most three concurrent workers. A successful encode replaces the destination MP4, preserving the previous export if rendering fails.
