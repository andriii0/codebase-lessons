import {Composition, getInputProps, registerRoot} from "remotion";
import {Lesson} from "./Lesson";
import {dimensions, duration, fps, type Playback} from "./timeline";

function Root() {
  const {playback} = getInputProps<{playback: Playback}>();
  const {width, height} = dimensions(playback);
  return <Composition id="Lesson" component={Lesson}
    defaultProps={{playback}} durationInFrames={duration(playback)}
    fps={fps} width={width} height={height} />;
}

registerRoot(Root);
