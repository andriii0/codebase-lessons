# Spoken delivery for Fish Audio

Write for one listener. Sound like a warm, attentive colleague walking through a problem together. Give the listener a reason to predict the next step. Let the evidence settle the question.

## Build the story before directing the voice

- Choose a single question a new viewer could answer after one viewing. Draft its one-sentence answer first. Use one concrete example and move secondary mechanisms to follow-up topics. Keep every condition needed for the answer to be true.
- Open with a familiar situation and a question in the first two short sentences. Give the viewer something to predict. Start with the problem the code solves. Only start with source code when the line itself is the puzzle. Skip greetings, teasers and generic promises.
- Explain the project's role in plain language before using a function name. Define technical terms when the listener needs them. Use a single spoken spelling for each acronym across recordings. Keep the original identifier on screen.
- Give each scene a distinct job. Move from context to a decision, then trace its effect and reveal the result. Combine jobs in short formats. Use only the steps needed to answer the question. A simple answer can arrive early.
- Pair every visual change with a short spoken sentence in the same order. For code, explain the consequence of a line. For a table, follow the row that changes the decision. For a formula, state the units and interpret the result. Avoid reading labels verbatim.
- Close with the answer in the same units as the opening question. Include the assumption that matters most. End there. A list of exceptions belongs in a clarification unless it changes the answer.
- Read the untagged script aloud. Split sentences with several conditions. Check the arithmetic, scope and units, the first visual against the question, and the final words against the prediction. Keep the recording within its format's time budget without padding.

## Direct the voice

Use native Fish cues in narration. In a multi-scene lesson, direct the opening and the most important turn explicitly. Let straightforward lines breathe without tags. Treat each scene as a separate recording. Re-establish its tone where needed.

| Intent | Direction | Placement |
| --- | --- | --- |
| Invite a prediction | `[curious]` | Before the question the listener can answer |
| Guide a trace | `[calm]` or `[relaxed]` | Before the first step of a dense explanation |
| Acknowledge a plausible mistake | `[empathetic]` | Before explaining why the mistake makes sense |
| Reveal an unexpected branch | `[surprised]` | At the actual reversal, once |
| Resolve the question | `[confident]` or `[satisfied]` | Before a verified outcome |
| Celebrate a genuine discovery | `[excited]` | Sparingly, away from dense numbers |

Use one primary emotion per sentence. Put a bracket cue immediately before the words it directs, with a space after it. Use ordinary punctuation for rhythm. Place `[break]` between thoughts to let a prediction land. Reserve `[long-break]` for a deliberate thinking pause. Neither specifies a duration. Keep pauses outside identifiers, values and units.

Wrap a short phrase in `<emphasis>…</emphasis>` to mark a contrast or `<slow>…</slow>` for a tricky threshold. Other available pairs are `<stress>`, `<soft>`, `<fast>`, `<forceful>` and `<whisper>`, each with its matching closing tag. Favor clarity over theatrical effects. Close each pair within the sentence. Avoid nested controls, stacked directions and whole paragraphs under emphasis. Use only the controls listed here for lessons.

## Keep speech and screen aligned

Say “the first item” for `items[0]`, “at least five milliseconds” for `>= 5 ms`, and “two point five percent” for `2.5%`. Preserve exact spellings in the visual data. Explain an identifier's role before spelling it out if the spelling matters. Keep literal square brackets, source code, Markdown, timing notes and stage directions out of spoken prose. Fish can interpret brackets as instructions.

Example of delivery for a hypothetical inclusive threshold, to use only when supported by the source

```text
[curious] The limit is five milliseconds. Does five itself count? [break] Let's check the comparison.
[calm] The rule says <slow>at least five milliseconds</slow>. That includes equality.
[confident] So <emphasis>five</emphasis> qualifies. Four falls below the limit.
```

Check the untagged reading. It should make sense without the screen and contain the same facts as the supplied material. Keep controls out of titles, cue labels, visual values, citations, example data and clarification prompts.
