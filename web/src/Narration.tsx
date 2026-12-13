import {Html5Audio, Sequence, staticFile} from "remotion";
import {frameAt, type Cue} from "./timeline";

export function Narration({cues}: {cues: Cue[]}) {
  return cues.map((cue) => {
    const from = frameAt(cue.start);
    return (
      <Sequence key={cue.scene_id} from={from} durationInFrames={frameAt(cue.end) - from}>
        <Html5Audio src={staticFile("narration/" + cue.audio)} pauseWhenBuffering />
      </Sequence>
    );
  });
}
