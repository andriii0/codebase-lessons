---
name: fish-audio-scriptwriter
description: Write or revise spoken scripts for Fish Audio with native emotion, pause and word-level controls. Use for codebase lesson narration, technical explainers, voiceover drafts and scene delivery edits. Skip API setup, voice cloning, music and video rendering.
---

# Fish Audio scriptwriter

Read [the speech guide](references/narration.md) before drafting. The Codebase Lessons writer uses the same guide in its system prompt.

For a new educational script, settle on one supported conclusion. Write the opening question and closing answer as a pair, then add only the example and decisions the listener needs. Plan each visual alongside its spoken phrase. Check scope, units, pronunciation and the untagged reading before adding performance cues. Use the project's preset for pace.

Keep the requested language, speaker, audience, duration and output format. For a standalone passage, return the performable text without labels or commentary unless requested. For a lesson, keep all performance cues inside `scenes[].narration`. Preserve the existing schema, claim IDs, citations, scene order and exact on-screen values when editing delivery. Rework the wording only within the requested scope.

For an emotion-only pass, compare the spoken words before and after removing the controls. Preserve qualifications, branch conditions, units and outcomes exactly. If a sentence is unclear, flag the ambiguity separately when the output format permits it.

Use the guide's small teaching vocabulary for project lessons. For standalone dramatic material, Fish also accepts natural-language directions in brackets. Pick a specific audible action such as `[chuckling]` or `[sighing]` only when the script calls for it. Avoid writing camera moves or private thoughts inside speech. For a requested voice comparison, keep the same passage and change one delivery choice at a time. Describe the intended sound as a direction until a recording has been heard.

## Provider references

- [Model controls and free tier](https://docs.fish.audio/developer-guide/models-pricing/models/s3-pro) covers scoped tags, normalization and model compatibility.
- [Emotion control](https://docs.fish.audio/developer-guide/core-features/emotions) covers expressions, delivery and pauses.

When targeting another model, check its controls before using scoped tags. Writing a script requires no API key or synthesis request.
