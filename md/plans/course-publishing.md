# Course publishing and reader progress

Build a text course from an ordered JSON configuration and serve its immutable lessons over HTTP.

1. Validate the course configuration and reuse the analyzer and script writer at one pinned source revision. Save the analysis and script for each lesson. Publish the completed build with an atomic pointer update. Bound retries on transient provider responses during batch generation.
2. Serve the published feed and individual lessons with FastAPI. Use an opaque cookie and SQLite to pin each reader to a build and persist position and understood lessons independently.
3. Exercise the SUE pilot configuration, the CLI, HTTP reads and updates, restart recovery, reader isolation and a failed rebuild. Use a deterministic local model server in automated tests.

Acceptance requires three readable lessons in configuration order, an intact published course after a later build fails, and exactly restored reader progress after restarting the server.

The CLI and HTTP implementation meet these criteria. Regression coverage is in [test_course.py](../../tests/test_course.py). The [pilot configuration](../../examples/sue-course.json) builds the three SUE lessons at the pinned revision.

Publishing checks also cover literal paths, invalid local inputs before generation, transient Windows manifest contention and incomplete course directories. Batch retries honor the provider's requested delay up to 60 seconds per retry.
