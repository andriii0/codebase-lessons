# Spoken delivery for Fish Audio

Write for one listener. Sound like a warm, attentive colleague walking through a problem together. Give the listener a reason to predict the next step. Let the evidence settle the question.

## Organize the explanation

- Open on a concrete choice, input, or surprising result supported by the source. Skip greetings and promises about what the lesson will cover.
- Give each scene one job. Name the relevant state, show what changes it, then say what the change means. Carry the last meaningful value into the next scene. Vary this pattern when a single sentence explains the step.
- For a code trace, say which condition fires and what runs next. For a table, follow the row that changes the decision. For a formula, name the units, substitute the values and interpret the result.
- End on the exact answer or a rule the listener can apply. Preserve exceptions, negations, uncertainty and the difference between “can” and “always”.
- Prefer short breath groups, active verbs and natural contractions. Alternate a short question with a fuller explanation. Read the draft aloud mentally. Split a sentence if a listener must remember several clauses to understand the verb. Use roughly 130–150 spoken English words per minute for planning. Recorded timing takes precedence.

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
