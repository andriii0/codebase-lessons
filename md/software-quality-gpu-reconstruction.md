# GPU cost reconstruction benchmark

The benchmark checks whether a model can predict SUE’s GPU cost output from the text of a lesson. It measures agreement with SUE on four inputs. The reviewer produces JSON predictions. It does not write or run code, watch the video or assess how well a person understands it.

## Results

Each experiment used the same four inputs three times per condition. A score of 12/12 means that all four predictions matched SUE in every run.

| Material | Experiment 1 runs, out of 4 | Total | Experiment 2 runs, out of 4 | Total |
| --- | --- | ---: | --- | ---: |
| Lesson | 1, 1, 1 | 3/12 | 4, 4, 4 | 12/12 |
| SUE documentation | 4, 3, 3 | 10/12 | 4, 4, 2 | 10/12 |
| Task alone | 3, 3, 2 | 8/12 | 4, 2, 4 | 10/12 |

The [pilot criteria](plans/gpu-reconstruction.md#decision-criteria) required 4/4 in every lesson run and a higher total than both controls. Only the second lesson met both criteria.

The [first lesson](first-generation-results.md) covered capacity selection and two unit costs. The [second](second-generation-results.md) focused on the cost of one million output tokens at full utilization. The question, learning objective, writing instructions and reviewer model changed together. Even the task-only score rose from 8/12 to 10/12. The comparison cannot isolate the effect of the revised script.

### Matches by case

Each cell shows the number of matches out of three in experiment 1 → experiment 2.

| Case and expected behavior | Lesson | Docs | Task |
| --- | ---: | ---: | ---: |
| C03 · Positive price and valid rates. Include both unit costs. | 0 → 3 | 2 → 2 | 2 → 3 |
| C06 · Zero requests per second. Keep the hourly price and omit the breakdown. | 0 → 3 | 3 → 3 | 1 → 2 |
| C09 · Missing price. Mark the cost basis unavailable. | 3 → 3 | 3 → 3 | 3 → 3 |
| C11 · Explicit zero price. Include the price and both zero unit costs. | 0 → 3 | 2 → 2 | 2 → 2 |

## Method

1. **Prepare the material.** The lesson condition includes the title, scene headings, transcript and visible steps. It excludes hidden claims, surrounding source code, separate example metadata and follow-up topics. The documentation condition uses the Benchmarking 2.0 section of SUE’s `benchmark/README.md`. The task-only condition receives just the shared instructions, field names and units.
2. **Collect the rules.** A reviewer separate from the script writer describes the calculation in up to 180 words. The runner rotates condition order and saves all nine rule sets before revealing any [inputs](../evaluation/case-inputs.json).
3. **Predict outputs.** Each of nine fresh requests receives the task, one saved rule set and the four inputs. The reviewer must make a prediction even when the rules leave a detail open.
4. **Score each case.** The [Python scorer](../evaluation/gpu_reconstruction.py) pairs predictions with [reference answers](../evaluation/reference-answers.json) by ID. Only the scorer receives the answers. One incorrect field fails the whole case.

| Checked field | Match required |
| --- | --- |
| Cost availability, hourly price presence, breakdown presence | Exact match on all three flags |
| Tokens per hour | Whole number |
| Requests per hour | One decimal place |
| Cost per thousand requests and per million output tokens | Four decimal places each |

The numeric checks apply when SUE returns a breakdown. The score excludes the hourly price amount, explanations and provenance.

## Errors and assumptions

**Experiment 1.** All three lesson runs omitted the hourly price on C03, C06 and C11. The script referred to a “valid price” without defining it. Run 1 allowed zero and left string conversion open. Run 2 rejected numeric strings. Run 3 required a positive price. No lesson prediction included a breakdown, so the unit-cost arithmetic could not be assessed separately.

Every supplied price was a JSON string. With the C03 rates fixed, SUE’s `_decimal` accepted both `3.759` and `"3.759"`. Both produced $1.1942 per thousand requests. The values `0` and `"0.00"` both produced $0.0000. A missing price made the cost basis unavailable. The reviewer never received these paired inputs, so the contribution of string parsing to the failures is unknown.

**Experiment 2.** All three lesson runs correctly required both measured rates to be positive and kept the hourly price on C06. They also accepted `"0.00"` and calculated cost per thousand requests. The second lesson leaves both details unstated. The score includes correct inferences beyond what the script teaches.

### Control errors

| Case | Difference from SUE | Experiment 1 | Experiment 2 |
| --- | --- | --- | --- |
| C03 | Reported 3,148 requests/hour instead of 3,147.8. Both unit costs matched. | Docs run 2, task run 2 | Docs run 3 |
| C06 | Returned a breakdown at zero requests/second. | Task runs 1 and 3 | Task run 2 |
| C11 | Treated zero as missing. All three flags failed. | Docs run 3, task run 3 | Docs run 3, task run 2 |

### Experiment 1 retry

The first task-only batch contained two empty decimal strings. Validation rejected it and the first retry was interrupted. The reported score uses the completed retry with the same rules, instructions, inputs and provider schema. The local validator now scores blanks as incorrect. Excluding the first repetition from all conditions gives 2/8 for the lesson, 6/8 for documentation and 5/8 for the task alone.

## Limits and follow-up tests

- The first results were known before the second experiment. Keep these inputs for regression checks and reserve fresh cases for independent evaluation.
- Separate arithmetic from parsing by testing the same rates with numeric and string prices. Report field accuracy alongside complete matches to distinguish rounding errors from missing breakdowns.
- Record whether each rule was stated, inferred or unspecified. Score the shared learning objective separately from implementation details such as input conversion.
- The [planned code reconstruction test](ROADMAP.md#executable-code-reconstruction) will run a generated function against fresh inputs. Measuring learning requires a [separate study](CONTEXT.md#evaluation) with viewers.

## Reproduction

Both lessons use `benchmark/gpu/evidence.py` at SUE commit `6ef176322cd4ffa37f43674a75ec4bb3cd7d45b2`. Its contents match the file at the reference revision in the case inputs. The [first configuration](../examples/sue-gpu-cost.json), reported scores and retry analysis remain available. The first experiment’s raw responses were removed before the second run.

The second experiment’s local directory contains `protocol.json`, nine rule files, nine prediction files and `scores.json`. Git excludes these files. With the directory present, rerun scoring from the project root without contacting a model.

```powershell
python evaluation/gpu_reconstruction.py --out build/evaluation/gpu-second --score-only
```

The command checks the saved inputs and file hashes, compares each prediction with the reference answers and verifies the totals against the saved report. The [offline tests](../tests/test_gpu_reconstruction.py) cover scoring, input isolation and changes to saved records.

To run a new experiment on the same local build, set `$env:REVIEWER_MODEL` to an independent reviewer and use a fresh output directory. This command makes model requests.

```powershell
python evaluation/gpu_reconstruction.py --repo ../sue-ai-infra --script build/course/builds/138dade92e1349ceb46fac2a95bd31ee/lesson-lesson-1/lesson-script.json --model $env:REVIEWER_MODEL --out build/evaluation/gpu-repeat
```
