# Fish Audio narration and Remotion playback

Generate a WAV from text or a validated lesson, then preview scene narration in a standalone Remotion component.

- [x] Configure the Fish API in the Python CLI. Default to the free model, reject unknown models and keep credentials out of browser assets.
- [x] Cache validated audio by voice, model, text and synthesis settings. Publish a playback manifest only after every scene succeeds.
- [x] Play the measured timeline in a separate React component. Verify scene changes, pause and seeking with a local audio fixture.

Offline acceptance covers request construction, failure recovery and cache reuse in pytest, a TypeScript and Vite build, and a two-scene playback check in the browser.

- [ ] Generate a live clip with a configured Fish account and voice ID, then audition the full lesson.
