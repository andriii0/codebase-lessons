# Second generation results

**What does a million GPU output tokens cost?** opens with a rental decision and gives a clear answer in 40 seconds. At $3.60 per hour and 500 output tokens per second, the example costs **$2.00 per million output tokens** at full utilization. The final scene explains why the actual bill can differ.

This export serves as the current demonstration version. The next lesson should connect the estimate to a decision in SUE, since a viewer can follow the arithmetic without seeing which part of the application produced the number or where to find it.

## What the pipeline produced

| Stage | Result |
| --- | --- |
| Course setup | One English lesson in *Understanding GPU Benchmarking*. The question asks how much it costs to generate one million tokens on a GPU. The objective specifies output tokens, measured throughput and full utilization. |
| Source analysis | Four claims, 12 cited excerpts and one open question about which price and rates apply to a particular GPU, model and workload. |
| Script | Four scenes, 127 spoken words, one worked example and three follow-up topics. The order is question, inputs, formula and takeaway. |
| Narration | Fish Audio produced four WAV clips at the `microlearning` preset’s 1.25× speed. The measured clips total 39.81 seconds, about 191 words per minute. |
| Video | Remotion exported `build/lesson-1.mp4` in the `paper` theme with captions. The MP4 lasts 39.808 seconds and contains 1,194 video frames at 1280×720 and 30 fps. |

The published script is `lesson-lesson-1/lesson-script.json` in course build `138dade92e1349ceb46fac2a95bd31ee`. Its four scene headings, spoken passages and visual steps match `web/public/narration/playback.json`. Each scene duration matches its WAV sample count.

## Comparison with the first lesson

| Measure | [First generation](first-generation-results.md) | Second generation |
| --- | --- | --- |
| Focus | Select capacity and calculate two unit costs | Estimate one unit cost |
| Opening | Code trace and benchmark selection | GPU rental and a question in the first five seconds |
| Delivery | 219 words at about 155 words/min | 127 words at about 191 words/min |
| Narration | 84.85 s at 1.00× | 39.81 s at 1.25× |
| Visuals | Dark layout, code, tables and formulas | Light layout, numbered inputs and formulas |
| Closing | Exceptions and missing data | Original unit, answer and utilization assumption |
| [AI reconstruction](software-quality-gpu-reconstruction.md) | 3/12 complete matches | 12/12 complete matches |

The second script cut 92 words and increased the speech rate. It falls below the [preset’s](../src/codebase_lessons/generation.py) 60–120 second target. The reconstruction test used the text and on-screen values. Its score cannot tell us whether the faster delivery helped viewers.

## Source and calculation checks

Both lessons use only `benchmark/gpu/evidence.py` at SUE revision `6ef176322cd4ffa37f43674a75ec4bb3cd7d45b2`. All 12 excerpts in the second analysis match their source lines. The script labels the numbers as hypothetical. The analysis leaves the real GPU price and workload rates open.

| Step | Calculation | Result |
| --- | --- | --- |
| Convert throughput to hourly output | 500 output tokens/s × 3,600 s/h | 1,800,000 output tokens/h |
| Price one million output tokens | $3.60/h ÷ 1,800,000 output tokens/h × 1,000,000 | **$2.00** |
| Check the other rate | 2 requests/s > 0 | Both rates are positive, so SUE can report the breakdown. |

The request rate is easy to mistake for an unused input. In `_gpu_cost_basis` (lines 163–190), SUE checks both rates before reporting either unit cost. With zero requests per second, it keeps a valid hourly price and omits the breakdown. The token formula itself uses only the hourly price and token throughput. A short caption could make the distinction explicit.

## What the viewer sees and hears

| Time | Observation | Change to test |
| --- | --- | --- |
| 00:00–00:05 | The question matches the voice and establishes the unit immediately. The rental situation gives the viewer no alternative to choose between. | Ask which of two GPUs costs less per million output tokens. |
| 00:05–00:18 | $3.60/h, 500 tokens/s and 2 requests/s replace one another. The large sequence numbers occupy space that could hold the earlier inputs. | Keep price and throughput visible. Mark the request rate as a condition for showing the estimate. |
| 00:18–00:26 | The first formula holds for roughly eight seconds while the voice reads several large numbers. | Move the 500 tokens/s label into the formula and reveal the hourly volume as it is spoken. |
| 00:26–00:31 | The second formula shrinks and wraps on the left. The answer is already visible as the voice starts the last calculation. | Reuse the hourly volume from the previous step. Pause before revealing $2.00 and keep the equation legible. |
| 00:31–00:40 | The closing estimate and idle-time warning are clear. The lesson ends without showing the result in SUE. | Highlight the matching value in the benchmark report, then explain when the estimate applies. |

The voice sounds clear and natural. The calculation is the part that feels rushed. The light palette makes the headings easy to scan, but replacing one static layout with another breaks the visual connection between the inputs and the answer. These are editorial observations. Viewer attention and comprehension remain open questions.

## Where the calculation fits in SUE

The analysis identified the path from measured performance to cost. The script omitted the function names and the project itself. The API and interface files below provide context for a future lesson and were outside the original analysis input.

1. In `benchmark/gpu/evidence.py`, `capacity()` (lines 122–143) takes the last passing load level before the first failure. `analyze()` (lines 234–238 and 282) passes those rates to `_gpu_cost_basis()` for a GPU run.
2. In `ui_api/gpu_benchmarks.py` (lines 333–334), the application stores the result of `analyze()` in `summary['evidence']`.
3. In `front/src/components/benchmark/EvidenceSection.tsx` (lines 23–33), `CostBasisText` shows the hourly price and the two unit costs under *At capacity (100% use)*.

A developer can use that estimate to compare runs of the same model and workload under the same latency targets. Paid idle time raises the effective cost per token. A useful follow-up would trace one value from the report back to the measurement and ask when it would be misleading.

## Next comparison

**Proposed opening.** *Why can a GPU that costs more per hour be cheaper to run?* Assume both GPUs meet the same workload requirements, have positive request rates and run at measured capacity.

| Hypothetical GPU | Hourly price | Output tokens/s | Cost per million output tokens |
| --- | ---: | ---: | ---: |
| A | $3.60 | 500 | $2.00 |
| B | $5.40 | 1,000 | $1.50 |

GPU B costs 50% more per hour and 25% less per million output tokens. Ask for a prediction first, reveal the two rates, then show where to check the answer in SUE.

Test one change at a time. Use the same passage, voice and layout except for the factor under comparison. Alternate viewing order across participants. Use fresh equivalent examples for scored questions to reduce the advantage of seeing the answer twice.

| Factor | Comparison | Evidence to collect |
| --- | --- | --- |
| Story | Current calculation versus the GPU choice with a report-to-code walkthrough | Can viewers choose the cheaper GPU, explain why and locate the estimate in SUE? |
| Design | Current paper layout, a minimal infographic and a dark code-focused layout | Can viewers read both rates and recover the units on a small screen? |
| Motion | Static formulas versus Vox-inspired animation with GPU cutouts, token flows, counters and labels that move into the equation | Can viewers reconstruct the calculation with new numbers? |
| Pace | Current 1.25× versus 1.15× and 1.10× within preset trials, then a short pause before the answer | Record calculation errors, rewinds and perceived pace. Keep speed inside the presets. |
| Voice | Current voice, a lower-register narrator and a more expressive alternative at matched pace and volume | Compare number recall, clarity and listener preference separately. |

Choose the version that best supports correct answers on a fresh example and an explanation of the utilization assumption. Use completion and preference to distinguish versions with similar comprehension. Defer the [split-screen experiment](plans/split-screen-evaluation.md) until the full-screen version meets the viewing criteria. Test whether any gain in completion comes at the expense of recall.
