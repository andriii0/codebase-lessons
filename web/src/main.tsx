import {createRoot} from "react-dom/client";
import {Player} from "@remotion/player";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {frameAt, Narration, type Playback} from "./Narration";

const fps = 30;
const manifestUrl = new URL("/narration/playback.json", window.location.href);
const root = createRoot(document.getElementById("root")!);

function Preview({playback}: {playback: Playback}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {cues} = playback;
  const index = cues.findIndex((cue) => frame < frameAt(cue.end, fps));
  const current = cues[index];

  return (
    <AbsoluteFill style={{background: "#1b2024", padding: "66px 80px 96px"}}>
      <Narration cues={cues} baseUrl={manifestUrl.href} />
      <div style={{display: "flex", gap: 8}}>
        {cues.map((cue, i) => (
          <div key={cue.scene_id} style={{
            height: 5, flex: cue.end - cue.start,
            background: i === index ? "#61e3df" : "#40494e",
          }}/>
        ))}
      </div>
      <p style={{fontSize: 24, color: "#61e3df", fontVariantNumeric: "tabular-nums"}}>
        Scene {index + 1} of {cues.length}
      </p>
      <div style={{
        marginBlock: "auto", lineHeight: 1.35, overflowWrap: "anywhere",
        fontSize: current.narration.length > 240 ? 34 : 43,
      }}>
        {current.narration}
      </div>
    </AbsoluteFill>
  );
}

async function start() {
  const response = await fetch(manifestUrl, {cache: "no-store"});
  if (response.status === 404 || response.headers.get("content-type")?.includes("text/html")) {
    root.render(<>
      <h1>Narration preview</h1>
      <p>Generate a lesson from the repository root, then reload this page.</p>
      <code>codebase-lessons narrate --lesson gpu-cost</code>
    </>);
    return;
  }
  if (!response.ok) throw new Error(`Cannot load narration (HTTP ${response.status}).`);
  const playback: Playback = await response.json();
  const {cues} = playback;
  if (!Array.isArray(cues) || !cues.length || cues.some((cue, index) =>
    cue.start !== (index ? cues[index - 1].end : 0) || !Number.isFinite(cue.end) ||
    frameAt(cue.end, fps) <= frameAt(cue.start, fps) || !/^[a-f0-9]{64}\.wav$/.test(cue.audio) ||
    typeof cue.narration !== "string"
  )) throw new Error("Invalid narration timeline.");

  root.render(<>
    <h1 style={{fontSize: "clamp(22px, 3vw, 36px)", letterSpacing: "-0.03em"}}>{playback.title}</h1>
    <Player component={Preview} inputProps={{playback}} fps={fps}
      compositionWidth={1280} compositionHeight={720}
      durationInFrames={frameAt(cues[cues.length - 1].end, fps)}
      style={{width: "100%"}} controls />
  </>);
}

start().catch((error) => root.render(<p role="alert">{error.message}</p>));
