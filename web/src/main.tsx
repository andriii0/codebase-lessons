import {useState} from "react";
import {createRoot} from "react-dom/client";
import {Player} from "@remotion/player";
import {Lesson} from "./Lesson";
import {dimensions, duration, fps, themes, type Playback} from "./timeline";

const container = document.getElementById("root")!;
const root = createRoot(container);

function Preview({playback, frames}: {playback: Playback; frames: number}) {
  const [theme, setTheme] = useState(playback.theme ?? "graphite");
  const {width, height} = dimensions(playback);
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  return <>
    <Player component={Lesson} inputProps={{playback: {...playback, theme}, reducedMotion}} fps={fps}
      compositionWidth={width} compositionHeight={height} durationInFrames={frames}
      style={{width: "100%"}} controls />
    <label className="theme-picker">Preview theme
      <select value={theme} onChange={(e) => setTheme(e.target.value as typeof theme)}>
        {themes.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
    </label>
    {playback.cues.some((cue) => !cue.visual) &&
      <p>Audio preview only. Run narrate again to include visual steps.</p>}
  </>;
}

async function start() {
  const response = await fetch("/narration/playback.json", {cache: "no-store"});
  if (response.status === 404 || response.headers.get("content-type")?.includes("text/html")) {
    root.render(<>
      <h1>Lesson preview</h1>
      <p>Generate a lesson from the repository root, then reload this page.</p>
      <code>codebase-lessons narrate --lesson gpu-cost</code>
    </>);
    return;
  }
  if (!response.ok) throw new Error(`Cannot load lesson (HTTP ${response.status}).`);
  const playback: Playback = await response.json();
  const frames = duration(playback);
  const {width, height} = dimensions(playback);
  container.style.width = `min(100%, ${width}px, calc((100dvh - 60px) * ${width / height}))`;
  document.title = playback.title + " · Codebase Lessons";
  root.render(<Preview playback={playback} frames={frames}/>);
}

start().catch((error) => root.render(<p role="alert">{error.message}</p>));
