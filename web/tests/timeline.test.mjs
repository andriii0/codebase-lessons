import assert from "node:assert/strict";
import test from "node:test";
import {captions, dimensions, duration, focusLine, frameAt, stepAt, stepStarts, themes, titles} from "../src/timeline.ts";

const cue = {scene_id: "one", narration: "First.", audio: "a".repeat(64) + ".wav", start: 0, end: 1.25};

test("preview and export share the preset orientation, including older playback files", () => {
  for (const preset of [undefined, "microlearning", "beginner", "deep-dive"]) {
    assert.deepEqual(dimensions({preset}), {width: 1280, height: 720});
  }
  assert.deepEqual(dimensions({preset: "shorts"}), {width: 720, height: 1280});
  assert.throws(() => dimensions({preset: "custom"}));
});

test("rounds cumulative scene boundaries once, including after a seek", () => {
  const cues = [cue, {...cue, scene_id: "two", start: cue.end, end: 2.5}];
  assert.equal(duration({cues}), 75);
  assert.equal(frameAt(cue.end), 38);
  assert.deepEqual([36, 0, 12, 13, 25, 0].map((frame) => stepAt(frame, stepStarts("One.", 3, 37))), [2, 0, 0, 1, 2, 0]);
});

test("rejects gaps, duplicate ids, unsafe media paths and sub-frame scenes", () => {
  for (const change of [{start: 1.4}, {scene_id: "one"}, {audio: "../other.wav"}, {end: 1.251}]) {
    const next = {...cue, scene_id: "two", start: cue.end, end: 2.5, ...change};
    assert.throws(() => duration({cues: [cue, next]}));
  }
});

test("caption pages preserve every word and cover the entire scene", () => {
  const words = "A short, readable caption. Now the next line gives a different value. Keep the final word.";
  const pages = captions(words);
  assert.ok(pages.length > 1);
  assert.equal(pages.map((page) => page.text).join(" "), words);
  assert.equal(pages.at(-1).until, 1);
});

test("uses cited lines for exact matches and avoids false highlights without a match", () => {
  const sources = [{excerpt: "total = 0\nif count > limit:\n    break"}];
  assert.equal(focusLine(sources, "break").index, 2);
  assert.equal(focusLine(sources, "the current limit").index, 1);
  assert.equal(focusLine(sources, "unrelated").score, 0);
});

test("each scene type can play under every theme", () => {
  for (const theme of themes) {
    for (const visual_type of Object.keys(titles)) {
      const visual = {cue: "Decision", visual_type, visible_values: ["Yes", "No"], sources: []};
      assert.equal(duration({theme, cues: [{...cue, visual}]}), 38);
    }
  }
  assert.throws(() => duration({theme: "unknown", cues: [cue]}));
});

test("rejects incomplete predictions and oversized diagrams before playback", () => {
  for (const [visual_type, count] of [["prediction", 1], ["architecture", 5], ["comparison", 3]]) {
    const visual = {cue: "Decision", visual_type, visible_values: Array(count).fill("step"), sources: []};
    assert.throws(() => duration({cues: [{...cue, visual}]}), /Invalid visual/);
  }
});

test("unequal spoken sentences move the reveal and preserve backward seeking", () => {
  const starts = stepStarts("A $3.60 example. Yes!", 2, 60);
  assert.deepEqual(starts, [0, 49]);
  assert.deepEqual([59, 0, 48, 49].map((frame) => stepAt(frame, starts)), [1, 0, 0, 1]);
  assert.deepEqual(stepStarts("One long sentence. Two. Three.", 3, 3), [0, 1, 2]);
  assert.deepEqual(stepStarts("One old phrase.", 3, 30), [0, 10, 20]);
});

test("a prediction caption never spoils the answer in the same sentence pair", () => {
  const text = "Will it fit? Yes, at $3.60.";
  const pages = captions(text);
  assert.deepEqual(pages.map(page => page.text), ["Will it fit?", "Yes, at $3.60."]);
  assert.equal(Math.ceil(pages[0].until * 75), stepStarts(text, 2, 75)[1]);
});
