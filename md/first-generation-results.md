# First generation results

**How SUE Calculates GPU Inference Costs** demonstrates that a course question can become a narrated MP4 with traceable calculations. The arithmetic holds up. The lesson spends almost 46 seconds on benchmark selection before showing the cost calculation. The next iteration should make one calculation easy to follow before expanding the course.

## What the pipeline produced

| Stage | Result |
| --- | --- |
| Course setup | One English lesson in [Understanding GPU Benchmarking](../examples/sue-gpu-cost.json), configured interactively in the CLI with the question, objective and source file. |
| Source analysis | Five claims, ten cited excerpts and one open question about the origin and coverage of the hourly price. |
| Script | Four scenes, 219 spoken words, one worked example and three follow-up topics. The `microlearning` preset targets 3–6 scenes and 60–120 seconds. |
| Narration | Fish Audio produced four WAV clips at the preset's 1.0× speed. The clips total 84.85 seconds, about 155 words per minute. All four can be reused without synthesis. |
| Video | Remotion exported a 1280×720 MP4 at 30 fps. It combines highlighted code, step tables, animated formulas and captions. The encoded video lasts about 84.84 seconds. |

The CLI reports progress, output paths and cache reuse. Preview and export share the playback timeline. The four available formats are `microlearning`, `shorts`, `beginner` and `deep-dive`. This result covers one lesson in one format.

## Source and calculation checks

The question was *How does SUE calculate GPU costs?* The objective was to understand how pricing and capacity affect inference costs. The analyzer received only `benchmark/gpu/evidence.py` at SUE revision `6ef176322cd4ffa37f43674a75ec4bb3cd7d45b2`. Its conclusions cover the calculation in that file. Where the hourly rate comes from and which charges it covers remain open.

All ten excerpts match their cited source ranges. The analysis and script request hashes match the current prompts, inputs and schemas. The five claims correctly trace the GPU path through `analyze` (lines 234–238 and 282), `operating_points` (64–114), `capacity` (122–143) and `_gpu_cost_basis` (163–190). `operating_points` sorts by concurrency. Capacity selection walks the supplied order and stops at the first failure.

Running the pinned functions on illustrative inputs reproduced the script's result. Concurrency 2 passes, 4 fails and 8 passes. The scan stops at 4 and keeps 2. At that point the example assumes 500 output tokens per second, 2 requests per second and a GPU price of $3.60 per hour.

| Unit | Hourly volume | Cost at full use of measured capacity |
| --- | --- | --- |
| Output tokens | 500 × 3,600 = 1,800,000 | $3.60 ÷ 1,800,000 × 1,000,000 = **$2.00 per million output tokens** |
| Requests | 2 × 3,600 = 7,200 | $3.60 ÷ 7,200 × 1,000 = **$0.50 per 1,000 requests** |

These are hypothetical inputs. A missing or invalid hourly price makes the basis unavailable. With a valid price, both measured rates must be valid and positive for SUE to return either unit cost. The example is a useful regression check for this lesson. Independent evaluation remains separate.

## Where the lesson loses the viewer

| Time | Observation | Revision |
| --- | --- | --- |
| 00:00–00:07 | A question about the benchmark rate is audible, but the first frame already highlights Python grouping logic. The viewer has no reason to care about that line yet. | Open with the hourly price, a clear unit and a question the viewer can answer. Show those values immediately. |
| 00:07–00:25 | The first scene packs five code highlights, repeated runs, two latency checks and the pooled error rate into 25 seconds. Long identifiers break across lines. | Briefly explain what the selected rate represents. Move the test criteria to a follow-up. |
| 00:25–00:46 | The 2 → 4 → 8 example makes the stopping rule concrete. Around 00:35 the voice has moved to the selected point while the table still highlights 8. | Keep this example for a lesson on capacity. Time each highlight to its spoken phrase. |
| 00:46–01:11 | The large formulas are the easiest visuals to follow. The cost per 1,000 requests first appears around 01:04.5, after the separate token calculation. | Demonstrate the request calculation first. Treat token pricing as a separate question. |
| 01:11–01:25 | The ending lists missing-data cases. The opening refers to cost per request, but the displayed result uses a thousand requests. | Close in the same unit used at the start, with the full-utilization assumption. Put missing-data cases in a clarification. |

The voice is clear but has little variation at the key reveal. It alternates between pronouncing SUE as a word and spelling it out. The dark layout leaves long static stretches and repeats highlighted code in a narrow side panel. The recorded scene boundaries match the WAV durations. Within each scene, [the timeline](../web/src/timeline.ts) divides visual steps evenly and estimates caption timing from character counts. Faster playback alone cannot align those steps to speech.

## Proposed changes to the scriptwriter

The [writer prompt](../src/codebase_lessons/lesson_scripts/prompt.py) loads the [speech guide](../src/codebase_lessons/lesson_scripts/fish-audio-scriptwriter/references/narration.md) directly and appends the [preset instructions](../src/codebase_lessons/generation.py). Editing only the standalone skill description would leave the CLI prompt unchanged.

1. **Choose the answer first.** Pick one learner question, one worked example and one takeaway. Reserve other claims for follow-ups. Keep any condition that changes the answer.
2. **Design the opening and closing together.** Establish the situation and the listener's decision in the first two sentences. Use identical units in the question, visual and final answer.
3. **Write the screen and voice together.** Give each scene one action. Pair each visible change with one spoken phrase. Show code only when that line explains the decision. Use existing tables and formulas until new layouts are available.
4. **Direct the performance last.** Choose one pronunciation per acronym. Place emotion cues on the question and reveal. Read the untagged text aloud and remove sentences that only repeat on-screen labels.
5. **Check before synthesis.** Verify every number against the cited rule, distinguish assumed inputs from measured results, and confirm the last sentence answers the first question. If the scene needs a second explanation, split it or move it to a clarification.

### Example rewrite for this lesson

> [curious] Your GPU costs three dollars and sixty cents an hour. What would a thousand requests cost if you kept it fully busy?
>
> In this example, SUE uses the last passing level before the first failure. It handles two requests a second. [break] That's seven thousand two hundred requests an hour.
>
> Divide three dollars and sixty cents by seven thousand two hundred, then multiply by a thousand. [confident] At full capacity, a thousand requests cost <emphasis>fifty cents</emphasis>.

The example assumes both measured rates are valid and positive. The screen should show the hourly price, then the hourly request count, then the cost in dollars per 1,000 requests. The draft illustrates the proposed structure.

## Next comparison

- **Pacing.** Keep generation speed inside the four presets. No independent speed flag or interactive speed prompt. A listening comparison of the 00:49–01:09 calculation segment at 1.5× and 2× favored 1.5× for number clarity. Treat this as a candidate for `shorts`. Compare it with the original after simplifying the script.
- **Voice and theme.** Audition a more expressive voice on the same passage. Try a light, high-contrast layout with larger captions and fewer repeated labels.
- **Layout.** Compare a full-screen explanation with a vertical 50/50 version that places the lesson above an optional gameplay clip. Use owned or licensed footage. Keep the script and voice identical across layouts.
- **Timing.** Align spoken numbers and visual changes using phrase or word timestamps. Check the first and last frame of each scene and seek across transitions in the player.

Evaluate each change separately. After one viewing, can a learner explain why 2 requests per second becomes 7,200 per hour, recover the $0.50 answer and name the utilization assumption? Track completion and understanding separately before generating more lessons.
