# Generation progress in the CLI

Show live activity and the next usable command for analysis, script writing, course publishing, narration and MP4 export. Preserve the existing standard output for callers that capture results.

- [x] Report work as it starts and distinguish generated artifacts from validated cache hits.
- [x] Show completion, output locations and next commands only after successful publication.
- [x] Verify custom paths, failures, retries, cache hits and timing with offline tests.

Acceptance requires accurate scene counts and durations, no new provider calls for reporting, and preserved output files on failure.
