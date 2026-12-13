"""Fish Audio synthesis and measured lesson playback data."""

import hashlib
import io
import json
import struct
import wave
from collections.abc import Callable
from dataclasses import dataclass, field
from http.client import HTTPException, responses
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from pydantic import Field

from ..code_analysis.models import Excerpt, Record, Text
from ..generation import DEFAULT_PRESET, LEGACY_SPEEDS, PRESETS, Preset, Theme
from ..lesson_scripts import LessonScript
from ..lesson_scripts.models import VisualSpec
from ..model_client import _NoRedirect, _http_error_detail


SETTINGS = json.loads(Path(__file__).with_name("settings.json").read_text(encoding="utf-8"))


@dataclass(frozen=True)
class FishAudio:
    api_key: str = field(repr=False)
    voice_id: str
    model: str = SETTINGS["default_model"]

    def __post_init__(self) -> None:
        if not self.api_key or not self.api_key.isascii() or not self.api_key.isprintable():
            raise ValueError("Set FISH_API_KEY to a valid Fish Audio key.")
        if not self.voice_id.strip():
            raise ValueError("Set FISH_VOICE_ID to the voice ID from the Fish Audio library.")
        if self.model not in SETTINGS["models"]:
            raise ValueError("Unknown FISH_MODEL. Choose one of: " + ", ".join(SETTINGS["models"]))

    def payload(self, text: str, *, speed: float = 1.0) -> bytes:
        if not text.strip():
            raise ValueError("Narration text is empty.")
        data = {"text": text, "reference_id": self.voice_id, "format": "wav", "latency": "normal"}
        if speed != 1.0:
            data["prosody"] = {"speed": speed}
        return json.dumps(data, ensure_ascii=False).encode("utf-8")

    def synthesize(self, payload: bytes) -> bytes:
        request = Request(SETTINGS["endpoint"], data=payload, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "model": self.model,
        })
        try:
            with build_opener(_NoRedirect()).open(request, timeout=180) as response:
                return _finalize_streamed_wav(response.read())
        except HTTPError as exc:
            with exc:
                detail = _http_error_detail(exc, self.api_key)
            raise ValueError(f"Fish Audio HTTP {exc.code}: {detail or responses.get(exc.code, 'Request failed')}") from None
        except (URLError, HTTPException, OSError) as exc:
            raise ValueError(f"Fish Audio request failed ({type(exc).__name__}).") from None


def _finalize_streamed_wav(data: bytes) -> bytes:
    # Fish Audio uses these placeholder lengths for its streamed 16-bit PCM WAV.
    # Leave ordinary WAVs alone so wav_duration can still detect truncated files.
    if (len(data) < 44 or data[:4] != b"RIFF" or data[8:16] != b"WAVEfmt "
            or data[36:40] != b"data" or struct.unpack_from("<I", data, 4)[0] != 0xFFFFFF24
            or struct.unpack_from("<I", data, 40)[0] != 0xFFFFFF00):
        return data

    fmt_size, encoding, channels = struct.unpack_from("<IHH", data, 16)
    block_size, bits = struct.unpack_from("<HH", data, 32)
    if (fmt_size, encoding, bits) != (16, 1, 16) or not channels or block_size != 2 * channels:
        raise ValueError("Invalid streamed Fish Audio WAV format.")
    if len(data) == 44 or (len(data) - 44) % block_size:
        raise ValueError("Empty or incomplete Fish Audio WAV.")

    result = bytearray(data)
    struct.pack_into("<I", result, 4, len(data) - 8)
    struct.pack_into("<I", result, 40, len(data) - 44)
    return bytes(result)


def wav_duration(data: bytes) -> float:
    try:
        with wave.open(io.BytesIO(data), "rb") as audio:
            frames = audio.getnframes()
            expected = frames * audio.getnchannels() * audio.getsampwidth()
            if not frames or not audio.getframerate() or len(audio.readframes(frames)) != expected:
                raise ValueError("Empty or incomplete Fish Audio WAV.")
            return frames / audio.getframerate()
    except (wave.Error, EOFError, struct.error) as exc:
        raise ValueError("Invalid Fish Audio WAV.") from exc


def write_clip(
    client: FishAudio, payload: bytes, output: Path, *, cache: bool = False,
    on_generate: Callable[[], None] | None = None,
) -> float:
    if output.suffix.lower() != ".wav":
        raise ValueError("Audio output must have a .wav extension.")
    if output.is_dir():
        raise ValueError("Expected a WAV file path.")
    if cache and output.is_file():
        try:
            return wav_duration(output.read_bytes())
        except ValueError:
            output.unlink(missing_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, delete=False) as pending:
        path = Path(pending.name)
    try:
        if on_generate:
            on_generate()
        data = client.synthesize(payload)
        duration = wav_duration(data)
        path.write_bytes(data)
        if cache:
            # Concurrent syntheses can differ in length. Keep the first published take.
            try:
                output.hardlink_to(path)
            except FileExistsError:
                return wav_duration(output.read_bytes())
        else:
            path.replace(output)
        return duration
    finally:
        path.unlink(missing_ok=True)


class Visual(VisualSpec):
    sources: list[Excerpt]


class Cue(Record):
    scene_id: Text
    narration: Text
    audio: Text = Field(pattern=r"^[a-f0-9]{64}\.wav$")
    visual: Visual | None = None
    start: float = Field(ge=0)
    end: float = Field(gt=0)


class Playback(Record):
    theme: Theme = "graphite"
    preset: Preset = DEFAULT_PRESET
    title: Text
    model: Text
    cues: list[Cue] = Field(min_length=1)


def narrate_lesson(
    client: FishAudio, lesson: LessonScript, directory: Path, *,
    on_generate: Callable[[int], None] | None = None,
    on_clip: Callable[[int, float], None] | None = None,
) -> Playback:
    spec = PRESETS[lesson.preset]
    legacy = lesson.format_version == 1
    speed = LEGACY_SPEEDS[lesson.preset] if legacy else spec.speed
    cues = []
    elapsed = 0.0
    claims = {claim.id: claim for claim in lesson.claims}
    for index, scene in enumerate(lesson.scenes, 1):
        payload = client.payload(scene.narration, speed=speed)
        key = hashlib.sha256(client.model.encode() + b"\0" + payload).hexdigest()
        clip = directory / f"{key}.wav"
        duration = write_clip(
            client, payload, clip, cache=True,
            on_generate=(lambda i=index: on_generate(i)) if on_generate else None,
        )
        if on_clip:
            on_clip(index, duration)
        sources = []
        if scene.visual_type == "code_trace":
            for claim_id in scene.claim_ids:
                for citation in claims[claim_id].citations:
                    if citation not in sources:
                        sources.append(citation)
        visual = Visual(cue=scene.cue, visual_type=scene.visual_type,
                        visible_values=scene.visible_values, sources=sources)
        cues.append(Cue(scene_id=scene.id, narration=scene.transcript, audio=clip.name,
                        start=elapsed, end=elapsed + duration, visual=visual))
        elapsed += duration
    return Playback(title=lesson.title, model=client.model, cues=cues, preset=lesson.preset,
                    theme="graphite" if legacy else spec.theme)
