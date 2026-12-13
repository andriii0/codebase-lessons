export const fps = 30;
const presets = ["microlearning", "shorts", "beginner", "deep-dive"] as const;

export const themes = ["graphite", "paper", "playful", "pastel", "neon", "minimal"] as const;
export const titles = {
  code_trace: "Code trace", step_table: "Step table", formula: "Formula",
  hook: "Question", context: "Context", prediction: "Predict", recap: "Takeaway",
  counter: "In numbers", data_flow: "Data flow", architecture: "Call path", comparison: "Compare",
};
export type Source = {path: string; start_line: number; end_line: number; excerpt: string};
export type Visual = {
  cue: string;
  visual_type: keyof typeof titles;
  visible_values: string[];
  sources: Source[];
};
export type Cue = {
  scene_id: string;
  narration: string;
  audio: string;
  start: number;
  end: number;
  visual?: Visual | null;
};
export type Playback = {theme?: typeof themes[number]; title: string; model: string; cues: Cue[]; preset?: typeof presets[number]};

export function dimensions({preset = "microlearning"}: Playback) {
  if (!presets.includes(preset)) throw new Error("Unknown lesson preset.");
  return preset === "shorts" ? {width: 720, height: 1280} : {width: 1280, height: 720};
}

// Round absolute timestamps to avoid accumulating errors across scene boundaries.
export const frameAt = (seconds: number) => Math.round(seconds * fps);

function validStepCount({visual_type, visible_values}: Visual) {
  const count = visible_values.length;
  switch (visual_type) {
    case "comparison": case "prediction": return count === 2;
    case "hook": case "recap": return count <= 2;
    case "context": case "counter": return count <= 3;
    case "architecture": case "data_flow": return count >= 2 && count <= 4;
    default: return true;
  }
}

export function duration(playback: Playback) {
  const {cues, theme = "graphite"} = playback;
  if (!themes.includes(theme)) throw new Error("Unknown lesson theme.");
  const ids = new Set<string>();
  if (!Array.isArray(cues) || !cues.length) throw new Error("No narration cues.");
  for (const [i, cue] of cues.entries()) {
    if (!cue.scene_id || ids.has(cue.scene_id) || cue.start !== (i ? cues[i - 1].end : 0) ||
        !Number.isFinite(cue.end) || frameAt(cue.end) <= frameAt(cue.start) ||
        !/^[a-f0-9]{64}\.wav$/.test(cue.audio) || typeof cue.narration !== "string" ||
        !cue.narration.trim()) throw new Error(`Invalid narration cue ${i + 1}.`);
    ids.add(cue.scene_id);
    const v = cue.visual;
    if (v && (!Object.hasOwn(titles, v.visual_type) ||
        typeof v.cue !== "string" || !v.cue.trim() || !Array.isArray(v.visible_values) || !v.visible_values.length ||
        !validStepCount(v) || v.visible_values.length > frameAt(cue.end) - frameAt(cue.start) ||
        v.visible_values.some((value) => typeof value !== "string" || !value.trim()) ||
        !Array.isArray(v.sources) || v.sources.some((s) => typeof s.excerpt !== "string" ||
          typeof s.path !== "string" || !Number.isInteger(s.start_line)))) {
      throw new Error(`Invalid visual data for ${cue.scene_id}.`);
    }
  }
  return frameAt(cues[cues.length - 1].end);
}

function sentenceOffsets(text: string) {
  const starts = [0];
  for (const match of text.matchAll(/[.!?]["'”]?\s+(?=\S)/gu)) {
    starts.push(match.index! + match[0].length);
  }
  return starts;
}

export function captions(text: string) {
  const phrases: {text: string; until: number}[] = [];
  const starts = sentenceOffsets(text);
  for (const [index, start] of starts.entries()) {
    const end = starts[index + 1] ?? text.length;
    const sentence = text.slice(start, end);
    let offset = 0;
    for (const word of sentence.matchAll(/\S+/g)) {
      const current = sentence.slice(offset, word.index).trim();
      if (current && (current.length + word[0].length >= 62 || (current.length >= 26 && /[,;:]$/.test(current)))) {
        phrases.push({text: current, until: (start + word.index!) / text.length});
        offset = word.index!;
      }
    }
    phrases.push({text: sentence.slice(offset).trim(), until: end / text.length});
  }
  return phrases;
}

// Estimate boundaries from spoken sentences. A mismatched script keeps even steps.
export function stepStarts(text: string, count: number, frames: number) {
  const starts = sentenceOffsets(text);
  const steps: number[] = [];
  for (let i = 0; i < count; i++) {
    const fraction = starts.length === count ? starts[i] / text.length : i / count;
    const frame = Math.ceil(fraction * frames);
    steps.push(Math.max(i ? steps[i - 1] + 1 : 0, Math.min(frames - count + i, frame)));
  }
  return steps;
}

export function stepAt(frame: number, starts: number[]) {
  const next = starts.findIndex((start) => start > frame);
  return next === -1 ? starts.length - 1 : Math.max(0, next - 1);
}

// Prefer a literal source match. For summaries, rank lines by shared identifiers.
export function focusLine(sources: Source[], value: string) {
  const tokens = (s: string) => s.toLowerCase().match(/[a-z_][a-z_0-9]*/g) ?? [];
  const keys = new Set(tokens(value).filter((word) => word.length > 2 && !["the", "and", "for", "not"].includes(word)));
  let best: {source: Source; index: number; score: number} | undefined;
  for (const source of sources) {
    for (const [index, raw] of source.excerpt.split(/\r?\n/).entries()) {
      if (!raw.trim()) continue;
      const line = new Set(tokens(raw));
      const score = raw.includes(value) ? Infinity :
        [...keys].reduce((sum, word) => sum + (line.has(word) ? word.length : 0), 0);
      if (!best || score > best.score) best = {source, index, score};
    }
  }
  return best;
}
