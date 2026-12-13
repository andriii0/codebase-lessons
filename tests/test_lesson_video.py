import json
import wave
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import pytest

from codebase_lessons.cli import main


@pytest.fixture
def renderer(monkeypatch):
    web = Path(__file__).resolve().parents[1] / "web"
    (web / "node_modules/@remotion/renderer").mkdir(parents=True, exist_ok=True)
    (web / "render.mjs").touch()
    monkeypatch.setattr("codebase_lessons.lesson_video.shutil.which", lambda name: "node")
    run = Mock()
    monkeypatch.setattr("codebase_lessons.lesson_video.subprocess.run", run)
    return run


def fixture_lesson():
    audio = "a" * 64 + ".wav"
    with wave.open(audio, "wb") as stream:
        stream.setparams((1, 2, 8000, 0, "NONE", ""))
        stream.writeframes(bytes(16000))
    return {
        "title": "Colors", "model": "fixture",
        "cues": [{"scene_id": "S1", "audio": audio, "start": 0.0, "end": 1.0,
                  "narration": "Red passes.", "visual": {"cue": "check-color", "visual_type": "step_table",
                  "visible_values": ["Red: pass"], "sources": []}}],
    }


def test_render_stages_only_selected_audio_and_preserves_previous_export(renderer, capsys):
    lesson = fixture_lesson()
    Path("playback.json").write_text(json.dumps(lesson))
    Path("unrelated.wav").write_bytes(b"other take")
    output = Path("previous.mp4")
    output.write_bytes(b"old")

    def render(command, cwd):
        stage = Path(command[2])
        assert cwd == Path(__file__).resolve().parents[1] / "web"
        assert json.loads((stage / "playback.json").read_bytes()) == lesson
        assert [p.name for p in (stage / "public/narration").iterdir()] == [lesson["cues"][0]["audio"]]
        (stage / "lesson.mp4").write_bytes(b"new")
        return CompletedProcess(command, 1 if renderer.call_count == 1 else 0)

    renderer.side_effect = render
    args = ["render", "--playback", "playback.json", "--out", str(output)]
    assert main(args) == 1
    assert output.read_bytes() == b"old"
    assert "Export complete" not in capsys.readouterr().err
    assert main(args) == 0
    report = capsys.readouterr()
    assert "Export complete" in report.err and "00:01.00" in report.err
    assert report.out.strip() == str(output)
    assert output.read_bytes() == b"new"
    assert not list(Path(".").glob("lesson-render-*"))


def test_render_finds_web_from_a_different_working_directory(renderer, monkeypatch, tmp_path):
    lesson = fixture_lesson()
    manifest = Path("playback.json").resolve()
    manifest.write_text(json.dumps(lesson))
    output = (tmp_path / "lesson.mp4").resolve()
    repository = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)

    def render(command, cwd):
        assert cwd == repository / "web"
        stage = Path(command[2])
        (stage / "lesson.mp4").write_bytes(b"new")
        return CompletedProcess(command, 0)

    renderer.side_effect = render
    assert main(["render", "--playback", str(manifest), "--out", str(output)]) == 0
    assert output.read_bytes() == b"new"


@pytest.mark.parametrize("override", [
    {"audio": "../private.wav"}, {"audio": "b" * 64 + ".wav"}, {"visual": None},
    {"end": 0.5}, {"start": 0.1, "end": 1.1},
])
def test_bad_playback_fails_before_render(renderer, override):
    lesson = fixture_lesson()
    lesson["cues"][0].update(override)
    Path("playback.json").write_text(json.dumps(lesson))
    assert main(["render", "--playback", "playback.json"]) == 1
    renderer.assert_not_called()
    assert not Path("build/lesson.mp4").exists()
