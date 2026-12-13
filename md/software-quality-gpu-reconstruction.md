# Software Quality | Reconstructing GPU cost rules from two lessons

The reviewer made **12/12 correct predictions with the second lesson**, compared with **3/12 with the first**. In the second experiment, documentation and the task alone each scored 10/12. The second lesson passed both [pilot criteria](plans/gpu-reconstruction.md) on the four repeated inputs, though the two experiments cannot be read as a pure before-and-after gain because the question, learning objective and reviewer model all changed between experiments. Within the second experiment, the lesson produced two more correct predictions than either control.

## Quality question

Can a reviewer recover how SUE decides when to report GPU costs and how it calculates them? The benchmark tests the rules a model can infer from a lesson’s transcript and visible text. The reviewer writes rules and predicts outputs. Python checks those predictions against SUE reference values. The test does not execute model-written code or measure what a person learns from watching the video.

The [first lesson](first-generation-results.md) covered capacity selection and two unit costs. The [second lesson](second-generation-results.md) asks what one million output tokens cost at full utilization. Both use the same SUE source file and the same illustrative price and rates. The second lesson narrows the objective, but the test still covers the full set of selected pricing fields.

## Results

Each run contains four distinct inputs. Each condition repeats those inputs three times. The denominators below count predictions, so 12/12 means four cases correct in all three repetitions.

| Material | First runs, out of 4 | First total | Second runs, out of 4 | Second total | Change in matches |
| --- | --- | ---: | --- | ---: | ---: |
| Lesson | 1, 1, 1 | 3/12 (25.0%) | 4, 4, 4 | **12/12 (100%)** | +9 |
| SUE documentation | 4, 3, 3 | 10/12 (83.3%) | 4, 4, 2 | 10/12 (83.3%) | 0 |
| Task alone | 3, 3, 2 | 8/12 (66.7%) | 4, 2, 4 | 10/12 (83.3%) | +2 |

The first lesson failed both criteria. The second scored 4/4 in every run and exceeded each control’s total. The task-only control also rose from 66.7% to 83.3% without receiving either lesson, which makes it difficult to attribute the higher lesson score to the revised script alone.

### Complete matches by input

Each cell shows first → second experiment, out of three repetitions.

| Case and expected behavior | Lesson | Docs | Task |
| --- | ---: | ---: | ---: |
| C03 · Positive price and valid rates. Include both unit costs. | 0 → 3 | 2 → 2 | 2 → 3 |
| C06 · Zero requests per second. Keep the hourly price and omit the breakdown. | 0 → 3 | 3 → 3 | 1 → 2 |
| C09 · Missing price. Mark the cost basis unavailable. | 3 → 3 | 3 → 3 | 3 → 3 |
| C11 · Explicit zero price. Include the price and both zero unit costs. | 0 → 3 | 2 → 2 | 2 → 2 |

## What explains the scores?

### First experiment

**Price validity.** The closing scene says “A valid price gives you the hourly basis.” It explains that both measured rates must be positive, but leaves the meaning of a valid price open. In run 2 the reviewer wrote “Assume numeric strings and booleans are not valid numbers.” In run 3 it required a strictly positive price. Run 1 allowed zero but did not specify string conversion. All three predictions omitted the hourly price on C03, C06 and C11. The missing breakdown on C03 and C11 follows from that decision. The lesson condition produced no numeric breakdown to evaluate.

**Source check.** SUE's `_decimal` (lines 52–59) parses finite nonnegative decimal values, including numeric strings. A separate local check held the C03 rates constant and changed only the price. Both `3.759` and `"3.759"` returned $1.1942 per thousand requests. Both `0` and `"0.00"` returned $0.0000. A missing value made the basis unavailable. This check establishes the source behavior. The reviewer was never given paired number and string inputs, so its sensitivity to representation remains a hypothesis.

**Other errors.** On C03 the second documentation and task runs reported 3,148 requests per hour instead of 3,147.8. Both unit costs were correct. On C06 the first and third task runs returned a breakdown despite zero requests per second. On C11 the third documentation and task runs treated zero as unavailable. The lesson's own worked example of $3.60 per hour at two requests per second still gives $0.50 per thousand requests at full utilization. A 25% reconstruction score does not mean 75% of the lesson's claims were false.

### Second experiment

All three lesson reconstructions required both measured rates to be positive. The narration explicitly mentions the positive request rate even though the displayed token formula uses only the token rate. On C06 the reviewer correctly kept the hourly price and omitted the breakdown every time. The first lesson also mentioned both rates, so that detail alone cannot explain the change.

The clearest limit is C11. The second lesson never explains whether zero is a valid price. All three rule sets assumed a nonnegative price, and all three predictions accepted `"0.00"`. The reviewer also inferred the cost per thousand requests, which the second video never calculates. A correct answer can come from an assumption.

| Failed control prediction | Difference from SUE |
| --- | --- |
| Documentation, run 3, C03 | Reported 3,148 requests/hour instead of 3,147.8. Both unit costs were correct. |
| Task alone, run 2, C06 | Returned a breakdown despite zero requests/second. |
| Documentation, run 3, and task alone, run 2, C11 | Treated zero as missing. Availability, price presence and breakdown presence all failed. |

## Method and controls

1. The lesson input contains the title, scene headings, transcript and visible steps. It excludes hidden claims, surrounding code, separate worked-example metadata and follow-up topics. The second input matches the published script and playback text for all four scenes.
2. The documentation condition uses the Benchmarking 2.0 section of SUE’s `benchmark/README.md`. The task-only condition receives no teaching material. Every condition receives the same field names, units and task.
3. A reviewer distinct from the writer reconstructs rules in at most 180 words. The runner rotates condition order and saves all nine rule sets before revealing the inputs. Each of nine fresh prediction requests receives the task, one frozen rule set and the four [inputs](../evaluation/case-inputs.json). Only the scorer reads the [reference answers](../evaluation/reference-answers.json).
4. The [Python scorer](../evaluation/gpu_reconstruction.py) matches IDs and checks availability, the presence of the hourly price and the presence of the capacity breakdown. When a breakdown is expected, it compares hourly tokens, hourly requests and both unit costs at 0, 1, 4 and 4 decimal places respectively. One wrong field fails the case. The score excludes the hourly price amount, explanatory text and provenance fields.

**First experiment retry.** The first task-only prediction batch included two empty decimal strings. Local validation rejected it before saving the full response. A restart interrupted the first retry. The completed retry used the same frozen rules, instructions, inputs and provider-facing schema. The local validator now preserves blank strings as incorrect values. The reported totals include that completed retry. Excluding the entire first repetition from all conditions gives lesson **2/8**, documentation **6/8**, task **5/8**. The ranking is unchanged.

## Limitations and evaluation decisions

- **Four reused inputs.** Repetition shows consistency on those inputs. The first results were known before the second experiment. Keep these cases as regression checks. Reserve fresh cases for the independent three-topic evaluation.
- **Several changes at once.** The question, learning objective, writing instructions and reviewer model all changed between the two experiments, so the score difference cannot isolate the effect of any single change.
- **Strong task-only baseline.** The task names the fields and units and asks for a best prediction even when the material is silent. Record which rules were explicit, inferred or unspecified before asking for predictions. Keep that coverage measure separate from correctness.
- **Parsing can mask arithmetic.** Every supplied hourly price is a JSON string. Pair numeric and string prices while holding rates fixed. Test arithmetic separately with valid numbers. Report field-level accuracy alongside complete matches so a rounding error and a missing breakdown remain distinguishable.
- **Different learning goals.** The second lesson teaches a single estimate. The benchmark also rewards input handling and request pricing. Score the shared objective separately and ask viewers to apply the calculation to a new example and locate it in SUE. Voice, animation and pacing require their own comparison.

## Reproduction and evidence

The [first configuration](../examples/sue-gpu-cost.json) and the second lesson use `benchmark/gpu/evidence.py` at SUE revision `6ef176322cd4ffa37f43674a75ec4bb3cd7d45b2`. Its contents match the file at the reference revision recorded in the case inputs. The first experiment is preserved through the recorded scores and retry analysis above; its raw response directory was cleared before the second run.

The second evidence directory, `build/evaluation/gpu-second/`, contains `protocol.json`, nine rule files, nine prediction files and `scores.json`. The protocol records the reviewer, source revision, script digest, material and cases. These generated files are local and excluded from Git. From the project root, replay the saved predictions without model calls using the project environment.

```powershell
python evaluation/gpu_reconstruction.py --out build/evaluation/gpu-second --score-only
```

The replay reproduced all three totals. The [offline tests](../tests/test_gpu_reconstruction.py) cover input isolation, source matching, strict IDs, numeric precision, incomplete outputs, resumption and altered records. Running the reviewer again can produce different answers.

For a new experiment on the same published script, set `$env:REVIEWER_MODEL` to an independent reviewer and choose a fresh directory. This command makes model requests.

```powershell
python evaluation/gpu_reconstruction.py --repo ../sue-ai-infra --script build/course/builds/138dade92e1349ceb46fac2a95bd31ee/lesson-lesson-1/lesson-script.json --model $env:REVIEWER_MODEL --out build/evaluation/gpu-repeat
```
