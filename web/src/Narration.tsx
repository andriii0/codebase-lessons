import {Html5Audio, Sequence, useVideoConfig} from "remotion";

export type Cue = {
  scene_id: string;
  narration: string;
  audio: string;
  start: number;
  end: number;
};

export type Playback = {
  title: string;
  model: string;
  cues: Cue[];
};

// Round absolute timestamps to avoid accumulating rounding errors between scenes.
export function frameAt(seconds: number, fps: number) {
  return Math.round(seconds * fps);
}

export function Narration({cues, baseUrl}: {cues: Cue[]; baseUrl: string}) {
  const {fps} = useVideoConfig();
  return cues.map((cue) => {
    const from = frameAt(cue.start, fps);
    return (
      <Sequence key={cue.scene_id} from={from} durationInFrames={frameAt(cue.end, fps) - from}>
        <Html5Audio src={new URL(cue.audio, baseUrl).href} pauseWhenBuffering />
      </Sequence>
    );
  });
}
