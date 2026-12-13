import {readFile} from "node:fs/promises";
import {availableParallelism} from "node:os";
import {join, resolve} from "node:path";
import {bundle} from "@remotion/bundler";
import {renderMedia, selectComposition} from "@remotion/renderer";

async function render(stage, browserExecutable) {
  const playback = JSON.parse(await readFile(join(stage, "playback.json"), "utf8"));
  console.error(`Lesson             ${playback.title}`);
  console.error(`Preset             ${playback.preset ?? "microlearning"}`);
  console.error(`Scenes             ${playback.cues.length}`);
  console.error("Preparing Remotion composition...");
  const serveUrl = await bundle({
    entryPoint: resolve("src/render.tsx"),
    publicDir: join(stage, "public"),
    outDir: join(stage, "bundle"),
  });
  const settings = {serveUrl, browserExecutable, inputProps: {playback}};
  const composition = await selectComposition({...settings, id: "Lesson"});
  console.error(`Video              ${composition.width}x${composition.height} at ${composition.fps} fps`);
  let last = -1;
  await renderMedia({
    ...settings,
    composition,
    codec: "h264",
    audioCodec: "aac",
    pixelFormat: "yuv420p",
    outputLocation: join(stage, "lesson.mp4"),
    concurrency: Math.min(3, availableParallelism()),
    onProgress: ({progress}) => {
      const percent = Math.floor(progress * 10) * 10;
      if (percent > last) {
        console.error(`Rendering          ${percent}%`);
        last = percent;
      }
    },
  });
}

render(...process.argv.slice(2)).catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
