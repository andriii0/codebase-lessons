# Continuous integration checks

## Objective

Check Python code quality, test coverage, the web player and the real MP4 export independently on pushes and pull requests. Keep live model calls and production recordings out of CI.

## Implementation and verification

- [x] Run Ruff on Python sources, tests, evaluation and the smoke script. Check existing violations before enabling the job.
- [x] Measure branch coverage with the deterministic Python suite. Publish a terminal summary and an HTML report. Enforce an 85% minimum across the application and evaluation code.
- [x] Run the existing Node tests, TypeScript check and Vite build in their own job.
- [x] Render a short synthetic lesson through the CLI and Remotion. Verify both streams, dimensions, frame rate and duration, and publish the checked MP4.
- [x] Validate the workflow with actionlint and run the checks locally. Document the commands and artifact locations.

## Acceptance

Each check can fail independently. A broken export or missing media stream fails the render job. Test inputs require neither credentials nor a generated course. The normal pytest suite still runs without a browser.
