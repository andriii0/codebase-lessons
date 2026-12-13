# Project context

Codebase Lessons helps developers answer a specific question about a repository. Each lesson connects an explanation and a worked example to lines of code at a fixed commit.

## Current workflow

The author chooses the questions, source files and lesson order. The CLI extracts claims and citations, then writes scenes, a worked example and suggested follow-up topics. The author can inspect the scripts before generating audio or video.

Each course uses one of four English lesson formats. Duration is a writing target. The recorded audio determines the final length.

| Preset | Target | Layout | Speech speed | Theme | Teaching style |
| --- | --- | --- | --- | --- | --- |
| `microlearning` (default) | 60-120 s | 16:9 | 1.25x | paper | One decision and a worked example |
| `shorts` | 30-60 s | 9:16 | 1.50x | playful | A prediction, the key step and one takeaway |
| `beginner` | 120-180 s | 16:9 | 1.00x | pastel | Definitions and a guided walkthrough |
| `deep-dive` | 180-300 s | 16:9 | 1.15x | neon | Decision points, edge cases and limits |

The [Remotion player](DECISIONS.md#use-remotion-for-narrated-lessons) previews one narrated lesson. The course API serves scripts and saves progress separately. See [current status](STATUS.md) for implementation details.

## Planned course feed

A learner scrolls through one lesson at a time. Selecting a topic opens an explanation of the relevant step. **Break this down** walks through the current explanation in smaller steps. Returning to the course restores the learner’s place.

- **Layout.** Keep the lesson list on the left, the video in the center and follow-up actions on the right. At 1440×900, show code and its example side by side. At 1280×720, collapse navigation first. Stack the two panels on narrow screens.
- **Playback.** Only the active lesson plays. Support the mouse wheel, arrow keys and previous/next buttons. Keep captions, seeking, volume and play controls in fixed positions. Show a play button when the browser blocks autoplay.
- **Visuals.** Highlight the step being explained. For capacity selection, move through the load table, retain the last passing level and highlight the matching `break` when the first level fails. Reduced motion should preserve each step without the transition.

## SUE pilot

The [pilot course](../examples/sue-course.json) covers three decisions in SUE AI Infra’s Benchmarking 2.0. Its `repo` path is relative to the configuration file and expects a sibling `sue-ai-infra` checkout.

| Lesson | Question to verify against SUE |
| --- | --- |
| Level assessment | Which concurrency levels pass the benchmark checks? |
| Capacity selection | How does `operating_points` order levels, and when does `capacity` stop or return `None`? |
| GPU cost | When is a cost breakdown available, and how are the two unit costs rounded? |

## Evaluation

**Script and playback.** Check claims against cited lines and recalculate worked examples. Compare narration, visible values and highlights at each step. Test voices on the same passage with numbers and identifiers. For each follow-up topic, check whether the response explains the selected claim and differs from the other follow-ups.

**Reconstruction.** The [case set](../evaluation/case-inputs.json) contains four inputs per topic. Score pass/fail for each level, capacity with its reason and lower-bound flag, and cost fields at SUE’s precision. For example, when all levels pass, the highest tested level may be the server limit or only a lower bound.

The [GPU pilot](software-quality-gpu-reconstruction.md) covers the four pricing cases. Reserve fresh cases for independent scoring across all three topics. Keep the reviewer, task and settings fixed across lesson, documentation and task-only conditions. Repeat each condition three times and report complete matches and field errors separately.

**Human understanding.** The proposed study gives each developer two comparable topics, one by video and one through documentation. Alternate topic assignment and order across participants. Measure accuracy on new examples, elapsed time and recall after several days. Record clarification requests separately. This design compares the two formats as a whole.
