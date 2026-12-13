"""Render and inspect a four-second lesson without a model, API key or saved course."""

import hashlib
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from fractions import Fraction
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "smoke" / "lesson.mp4"
RATE = 8000
TONES = (440, 660)
SECONDS = 2


def media_tool(name: str) -> Path:
    # Remotion installs platform-specific binaries alongside the renderer.
    binary = name + (".exe" if sys.platform == "win32" else "")
    tools = ROOT / "web/node_modules/@remotion"
    for path in tools.glob(f"compositor-*/{binary}"):
        return path.resolve()
    if system := shutil.which(name):
        return Path(system)
    raise RuntimeError(f"Missing {name}. Run npm --prefix web ci or install FFmpeg.")


def write_lesson(folder: Path) -> Path:
    cues = []
    for i, frequency in enumerate(TONES):
        samples = [round(3000 * math.sin(2 * math.pi * frequency * n / RATE)) for n in range(RATE * SECONDS)]
        data = struct.pack(f"<{len(samples)}h", *samples)
        audio = hashlib.sha256(data).hexdigest() + ".wav"
        with wave.open(str(folder / audio), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", ""))
            stream.writeframes(data)
        label = f"{frequency} Hz"
        cues.append({
            "scene_id": f"S{i + 1}", "audio": audio, "start": i * SECONDS, "end": (i + 1) * SECONDS,
            "narration": f"Tone {i + 1} plays at {frequency} hertz.",
            "visual": {"cue": f"Tone {i + 1}", "visual_type": "counter",
                       "visible_values": [f"Frequency: {label}"], "sources": []},
        })
    manifest = folder / "playback.json"
    manifest.write_text(json.dumps({
        "title": "Two tones", "model": "synthetic", "theme": "paper", "preset": "microlearning", "cues": cues,
    }), encoding="utf-8")
    return manifest


def check_export(path: Path) -> None:
    raw = subprocess.check_output([
        media_tool("ffprobe"), "-v", "error", "-show_streams", "-of", "json", path,
    ])
    streams = {stream["codec_type"]: stream for stream in json.loads(raw)["streams"]}
    video = streams.get("video", {})
    audio = streams.get("audio", {})
    duration = SECONDS * len(TONES)
    if video.get("codec_name") != "h264" or audio.get("codec_name") != "aac":
        raise ValueError("Expected H.264 video and AAC audio.")
    if (video["width"], video["height"]) != (1280, 720) or Fraction(video["avg_frame_rate"]) != 30:
        raise ValueError("Expected 1280x720 at 30 fps.")
    for stream in (video, audio):
        if not math.isclose(float(stream["duration"]), duration, abs_tol=1 / 30):
            raise ValueError(f"Unexpected {stream['codec_type']} duration: {stream['duration']}")

    ffmpeg = media_tool("ffmpeg")
    wav = subprocess.check_output([
        ffmpeg, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(RATE), "-f", "wav", "-",
    ])
    with wave.open(BytesIO(wav)) as decoded:
        samples = decoded.readframes(duration * RATE)

    frames = []
    for i, frequency in enumerate(TONES):
        midpoint = i * SECONDS + SECONDS / 2
        # Count rising zero crossings over one second away from AAC boundaries.
        offset = round((midpoint - 0.5) * RATE)
        window = struct.unpack_from(f"<{RATE}h", samples, 2 * offset)
        crossings = sum(window[n - 1] <= 0 < window[n] for n in range(1, RATE))
        if abs(crossings - frequency) > 3 or max(window) < 500:
            raise ValueError(f"Expected a {frequency} Hz tone in scene {i + 1}, got {crossings} Hz.")
        frame = subprocess.check_output([
            ffmpeg, "-v", "error", "-ss", str(midpoint), "-i", path, "-frames:v", "1",
            "-vf", "crop=960:360,scale=160:60", "-c:v", "png", "-f", "image2pipe", "-",
        ])
        if not frame:
            raise ValueError(f"Could not decode scene {i + 1}.")
        frames.append(frame)
    if frames[0] == frames[1]:
        raise ValueError("Both scenes show the same frame.")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT.parent) as temp:
        manifest = write_lesson(Path(temp))
        video = Path(temp) / "lesson.mp4"
        subprocess.run([
            sys.executable, "-m", "codebase_lessons.cli", "render",
            "--playback", manifest, "--output", video,
        ], check=True, cwd=ROOT)
        check_export(video)
        video.replace(OUTPUT)
    print(f"Verified both scenes and tones in {OUTPUT}")


if __name__ == "__main__":
    main()
