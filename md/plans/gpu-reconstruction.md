# GPU cost reconstruction pilot

## Question

Can a fresh reviewer reconstruct the behavior of GPU pricing from the first lesson more accurately than from the Benchmarking 2.0 documentation or the task alone?

## Protocol

- [x] Freeze the original lesson transcript and visible steps, Git-pinned documentation, four cost inputs, request templates and reviewer settings. Exclude hidden citations, model outputs from production and all reference answers from reviewer context. Check that the source file matches across revisions.
- [x] Use a different reviewer model from the lesson writer. Rotate condition order across three repetitions. Record the rules for all nine independent requests before sending any inputs. Use only those rules plus the common task and inputs in nine fresh prediction requests.
- [x] Match predictions by ID. Require exact availability and presence of hourly and capacity fields. Compare the four capacity numbers at the precision in the reference contract. Score each case only when every required field matches. Report field errors and repeated outcomes separately.
- [x] Exercise the scorer and context isolation offline. Verify references against the pinned source. Run the pilot, retain evidence and independently replay scoring.
- [x] Record findings and limitations in a Software Quality report before changing the lesson.

See [Software Quality results](../software-quality-gpu-reconstruction.md) for scores, field errors and the retry sensitivity check.

## Decision criteria

A fully reliable reconstruction on this sample requires all four cases correct in each of the three runs. A comparative advantage requires strictly more fully correct predictions than both controls. These are pilot criteria, not population estimates. Record failures even if caused by arithmetic or ambiguity. Treat any cases used to revise teaching material as regression cases and replace them before independent scoring. Human learning and the full three-topic evaluation remain separate.
