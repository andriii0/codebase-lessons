"""Stage a single measured lesson for the local Remotion renderer."""

import math
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .lesson_audio import Playback, wav_duration


def render_video(manifest: Path, output: Path, browser: Path | None = None) -> Playback:
    if output.suffix.lower() != ".mp4" or output.is_dir() or output.resolve() == manifest.resolve():
        raise ValueError("Choose a separate .mp4 output file.")
    playback = Playback.model_validate_json(manifest.read_bytes())
    if any(cue.visual is None for cue in playback.cues):
        raise ValueError("Missing visual data. Run narrate again with the same cache directory.")
    web = Path(__file__).resolve().parents[2] / "web"
    node = shutil.which("node")
    if not node or not (web / "render.mjs").is_file() or not (web / "node_modules/@remotion/renderer").is_dir():
        raise ValueError("Run from the project root with Node.js installed and run npm --prefix web ci.")
    if browser and not browser.is_file():
        raise ValueError(f"Browser executable not found: {browser}")

    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="lesson-render-", dir=output.parent.resolve()) as temp:
        stage = Path(temp)
        assets = stage / "public/narration"
        assets.mkdir(parents=True)
        durations: dict[str, float] = {}
        previous = 0.0
        for cue in playback.cues:
            if cue.audio not in durations:
                source = manifest.parent / cue.audio
                if source.is_symlink() or not source.is_file():
                    raise ValueError(f"Missing or invalid WAV for scene {cue.scene_id}: {source}")
                data = source.read_bytes()
                durations[cue.audio] = wav_duration(data)
                (assets / cue.audio).write_bytes(data)
            if cue.start != previous or not math.isclose(
                cue.end - cue.start, durations[cue.audio], rel_tol=0, abs_tol=0.000001
            ):
                raise ValueError(f"Timeline does not match the WAV for scene {cue.scene_id}.")
            previous = cue.end
        (stage / "playback.json").write_text(playback.model_dump_json(exclude_unset=True), encoding="utf-8")
        command = [node, "render.mjs", str(stage)]
        if browser:
            command.append(str(browser.resolve()))
        result = subprocess.run(command, cwd=web)
        video = stage / "lesson.mp4"
        if result.returncode or not video.is_file() or not video.stat().st_size:
            raise ValueError("Remotion export failed. Check the renderer output above.")
        video.replace(output)
    return playback
