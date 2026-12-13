import {useEffect, useMemo, useState} from "react";
import {AbsoluteFill, Sequence, useCurrentFrame, useDelayRender} from "remotion";
import "@fontsource-variable/instrument-sans";
import "@fontsource/ibm-plex-mono/latin-500.css";
import {Narration} from "./Narration";
import {VisualStep} from "./VisualStep";
import {captions, frameAt, stepAt, stepStarts, titles, type Playback, type Cue} from "./timeline";
import "./lesson.css";

const format = (n: number) => String(n).padStart(2, "0");

function Scene({cue, index, total, reduced}: {cue: Cue; index: number; total: number; reduced: boolean}) {
  const frame = useCurrentFrame();
  const frames = frameAt(cue.end) - frameAt(cue.start);
  const phrases = useMemo(() => captions(cue.narration), [cue.narration]);
  const caption = phrases.find((phrase) => frame < Math.ceil(phrase.until * frames)) ?? phrases[phrases.length - 1];
  const visual = cue.visual;
  const count = visual?.visible_values.length ?? 1;
  const starts = useMemo(() => stepStarts(cue.narration, count, frames), [cue.narration, count, frames]);
  if (!visual) return <div className="legacy">{caption.text}</div>;
  const step = stepAt(frame, starts);
  const age = frame - starts[step];
  const length = (starts[step + 1] ?? frames) - starts[step];
  const enter = reduced || length < 3 ? 1 : 1 - (1 - Math.min(1, age / Math.min(12, length - 1))) ** 3;
  const title = visual.cue.replace(/[-_]+/g, " ").trim();

  return <>
    <div className="scene-title">
      <h1 style={{fontSize: Math.min(48, 1400 / Math.max(1, title.length))}}>
        {title.charAt(0).toUpperCase() + title.slice(1)}
      </h1>
      <span>{titles[visual.visual_type]} &nbsp; / &nbsp; {format(index + 1)} of {format(total)}</span>
    </div>
    <div className="stage">
      <VisualStep visual={visual} step={step} enter={enter} progress={reduced ? 1 : (age + 1) / length} />
    </div>
    <div className="caption"><span>{caption.text}</span></div>
  </>;
}

export function Lesson({playback, reducedMotion = false}: {playback: Playback; reducedMotion?: boolean}) {
  const frame = useCurrentFrame();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [handle] = useState(() => delayRender("Loading local lesson fonts"));
  useEffect(() => {
    Promise.all([
      document.fonts.load('600 32px "Instrument Sans Variable"'),
      document.fonts.load('500 24px "IBM Plex Mono"'),
    ]).then(() => continueRender(handle)).catch(cancelRender);
  }, [handle, continueRender, cancelRender]);
  const {cues} = playback;
  return <AbsoluteFill data-theme={playback.theme ?? "graphite"} className={playback.preset === "shorts" ? "lesson portrait" : "lesson"}>
    <Narration cues={cues}/>
    <div className="mast">
      <svg width="35" height="27" viewBox="0 0 35 27" aria-hidden="true">
        <path d="M10 5 2 13.5 10 22M25 5l8 8.5-8 8.5M21 1l-7 25" stroke="currentColor"
          strokeWidth="3" strokeLinejoin="round" fill="none"/>
      </svg>
      <span>{playback.title}</span>
      <div className="track">{cues.map((cue) => {
        const start = frameAt(cue.start);
        const length = frameAt(cue.end) - start;
        const ratio = Math.min(1, Math.max(0, (frame - start + 1) / length));
        return <div key={cue.scene_id} style={{flex: length}}><div style={{transform: `scaleX(${ratio})`}}/></div>;
      })}</div>
    </div>
    {cues.map((cue, i) => <Sequence key={cue.scene_id} from={frameAt(cue.start)}
      durationInFrames={frameAt(cue.end) - frameAt(cue.start)} layout="none">
      <Scene cue={cue} index={i} total={cues.length} reduced={reducedMotion}/>
    </Sequence>)}
  </AbsoluteFill>;
}
