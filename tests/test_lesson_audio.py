import json
import struct
import wave
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

from codebase_lessons.cli import main
from codebase_lessons.lesson_audio import SETTINGS, Playback, Visual


def test_playback_rejects_prediction_without_answer():
    with pytest.raises(ValueError, match="prediction expects"):
        Visual(cue="Decision", visual_type="prediction", visible_values=["Will it fit?"], sources=[])


def wav(seconds=1):
    buffer = BytesIO()
    with wave.open(buffer, "wb") as stream:
        stream.setparams((1, 2, 8000, 0, "NONE", ""))
        stream.writeframes(bytes(int(seconds * 8000) * 2))
    return buffer.getvalue()


@pytest.fixture
def send(monkeypatch):
    opener = Mock()
    monkeypatch.setattr("codebase_lessons.lesson_audio.build_opener", lambda handler: opener)
    Path(".env").write_text("FISH_API_KEY=test-secret\nFISH_VOICE_ID=voice-one\n")
    return opener.open


def test_free_model_and_text_file(send):
    send.return_value = BytesIO(wav())
    Path("sample.txt").write_text("Тест", encoding="utf-8-sig")
    assert main(["narrate", "--file", "sample.txt"]) == 0
    assert Path("speech.wav").read_bytes() == wav()
    sent = send.call_args.args[0]
    assert sent.get_method() == "POST"
    assert sent.full_url == SETTINGS["endpoint"]
    assert sent.get_header("Authorization") == "Bearer test-secret"
    assert sent.get_header("Model") == SETTINGS["default_model"]
    assert SETTINGS["default_model"].endswith("-free")
    assert json.loads(sent.data) == {
        "text": "Тест", "reference_id": "voice-one", "format": "wav", "latency": "normal",
    }


def streamed_wav(data):
    # Fish Audio streams PCM with placeholder RIFF and data lengths.
    header = bytearray(data[:44])
    struct.pack_into("<I", header, 4, 0xFFFFFF24)
    struct.pack_into("<I", header, 40, 0xFFFFFF00)
    return bytes(header) + data[44:]


def test_narrate_finalizes_stream_lengths_without_changing_samples(send, capsys):
    audio = wav(1.25)[:44] + bytes(range(250)) * 80
    send.return_value = BytesIO(streamed_wav(audio))
    assert main(["narrate", "--text", "Hello"]) == 0
    assert Path("speech.wav").read_bytes() == audio
    assert "1.25 s" in capsys.readouterr().out
    send.assert_called_once()


@pytest.mark.parametrize("data", [
    streamed_wav(wav(0)),
    streamed_wav(wav()[:-1]),
    streamed_wav(wav())[:40] + wav()[40:-2],  # Only the outer length is a placeholder.
])
def test_invalid_stream_preserves_previous_clip(send, data):
    target = Path("speech.wav")
    target.write_bytes(wav(2))
    send.return_value = BytesIO(data)
    assert main(["narrate", "--text", "Hello"]) == 1
    assert target.read_bytes() == wav(2)


@pytest.mark.parametrize("name,value", [
    ("FISH_API_KEY", ""), ("FISH_VOICE_ID", " "), ("FISH_MODEL", "typo"),
])
def test_bad_configuration_never_sends(send, monkeypatch, capsys, name, value):
    monkeypatch.setenv(name, value)
    assert main(["narrate", "--text", "Hello"]) == 1
    assert name in capsys.readouterr().err
    send.assert_not_called()


def test_input_errors_precede_synthesis(send):
    Path("original.wav").write_bytes(wav())
    for args in (["--file", "original.wav", "--out", "original.wav"], ["--text", " "],
                 ["--text", "Hi", "--out", "wrong.mp3"], ["--script", "missing.json"]):
        assert main(["narrate", *args]) == 1
    send.assert_not_called()
    assert Path("original.wav").read_bytes() == wav()


def test_failed_response_preserves_audio_and_redacts_key(send, capsys):
    target = Path("speech.wav")
    target.write_bytes(wav())
    send.side_effect = [
        HTTPError("url", 429, "test-secret", {}, BytesIO(b'{"detail":"limit for test-secret"}')),
        BytesIO(b"bad"), BytesIO(wav()[:-2]), BytesIO(wav(0)), TimeoutError(),
    ]
    for _ in range(5):
        assert main(["narrate", "--text", "Hi"]) == 1
        assert target.read_bytes() == wav()
    errors = capsys.readouterr().err
    assert "429" in errors and "test-secret" not in errors


def test_lesson_resume_timeline_and_cache_keys(send, monkeypatch, capsys):
    script = {
        "revision": "rev", "files": ["a"], "source_question": "What?", "objective": "Read",
        "model": "writer", "title": "Colors",
        "claims": [{"id": "C1", "text": "Colors", "citations": [
            {"path": "a", "start_line": 1, "end_line": 1, "excerpt": "red, blue"},
        ]}],
        "scenes": [
            {"id": color, "cue": color, "narration": color, "visual_type": "code_trace",
             "visible_values": [color], "claim_ids": ["C1"]} for color in ("red", "blue")
        ],
        "worked_example": {"prompt": "Read", "steps": ["Look"], "outcome": "red", "claim_ids": ["C1"]},
        "clarification_topics": [
            {"id": label, "label": label, "prompt": label, "claim_ids": ["C1"]}
            for label in ("Source", "Value")
        ],
    }
    Path("script.json").write_text(json.dumps(script))
    directory = Path("web/public/narration")
    directory.mkdir(parents=True)
    manifest = directory / "playback.json"
    manifest.write_text(json.dumps(script))
    assert main(["narrate", "--script", str(manifest)]) == 1
    send.assert_not_called()
    assert json.loads(manifest.read_bytes()) == script
    manifest.write_bytes(b"previous")
    args = ["narrate", "--script", "script.json"]
    send.side_effect = [BytesIO(wav(1.25)), TimeoutError(), BytesIO(wav(2))]
    assert main(args) == 1
    assert manifest.read_bytes() == b"previous"
    failed = capsys.readouterr()
    assert "[2/2] Scene 2   Requesting Fish Audio" in failed.err
    assert "Narration complete" not in failed.err and "Next " not in failed.err
    assert main(args) == 0
    resumed = capsys.readouterr()
    assert resumed.out.strip() == str(manifest)
    assert "[1/2] Scene 1   Cached" in resumed.err and "[2/2] Scene 2   Generated" in resumed.err
    assert "00:03.25" in resumed.err
    assert "Generated          1" in resumed.err and "Cached             1" in resumed.err
    assert "test-secret" not in resumed.err and "voice-one" not in resumed.err
    assert main(args) == 0
    reused = capsys.readouterr().err
    assert "Generated          0" in reused and "Cached             2" in reused
    assert "Requesting Fish Audio" not in reused
    assert "codebase-lessons render --out build/script.mp4" in reused
    assert [json.loads(c.args[0].data)["text"] for c in send.call_args_list] == ["red", "blue", "blue"]
    first = Playback.model_validate_json(manifest.read_bytes())
    assert [(cue.start, cue.end) for cue in first.cues] == [(0, 1.25), (1.25, 3.25)]
    assert b"test-secret" not in manifest.read_bytes()
    trace = first.cues[0].visual
    assert trace.cue == "red" and trace.visible_values == ["red"]
    assert trace.sources[0].excerpt == "red, blue"
    script["scenes"][1].update(visual_type="formula", visible_values=["2 + 3 → 5"])
    Path("script.json").write_text(json.dumps(script))
    assert main(args) == 0
    assert send.call_count == 3
    formula = Playback.model_validate_json(manifest.read_bytes()).cues[1].visual
    assert formula.visual_type == "formula" and formula.sources == []
    assert formula.visible_values == ["2 + 3 → 5"]
    (directory / first.cues[0].audio).write_bytes(b"corrupt")
    send.side_effect = lambda *a, **kw: BytesIO(wav())
    assert main(args) == 0
    assert send.call_count == 4
    assert "[1/2] Scene 1   Generated" in capsys.readouterr().err
    line = "[calm] <emphasis>red</emphasis>"
    script["scenes"][0]["narration"] = line
    Path("script.json").write_text(json.dumps(script))
    assert main(args) == 0
    assert send.call_count == 5
    assert json.loads(send.call_args.args[0].data)["text"] == line
    directed = Playback.model_validate_json(manifest.read_bytes())
    assert directed.cues[0].narration == "red"
    assert directed.cues[0].audio != first.cues[0].audio
    assert directed.cues[1].audio == first.cues[1].audio
    monkeypatch.setenv("FISH_VOICE_ID", "voice-two")
    assert main(args) == 0
    assert send.call_count == 7
    other = next(model for model in SETTINGS["models"] if model != first.model)
    monkeypatch.setenv("FISH_MODEL", other)
    assert main(args) == 0
    assert send.call_count == 9
    assert send.call_args.args[0].get_header("Model") == other
    assert first.preset == "microlearning"
    assert "prosody" not in json.loads(send.call_args.args[0].data)
    assert first.theme == "graphite"
    script["format_version"] = 2
    for preset, speed, theme in [
        ("shorts", 1.5, "playful"), ("microlearning", 1.25, "paper"),
        ("deep-dive", 1.15, "neon"), ("beginner", 1.0, "pastel"),
    ]:
        script["preset"] = preset
        Path("script.json").write_text(json.dumps(script))
        send.reset_mock()
        assert main(args) == 0
        assert main(args) == 0
        if speed == 1.0:
            send.assert_not_called()  # Same text, voice, model and speed as the legacy clips.
        else:
            assert send.call_count == 2
            assert json.loads(send.call_args.args[0].data)["prosody"] == {"speed": speed}
        playback = Playback.model_validate_json(manifest.read_bytes())
        assert (playback.preset, playback.theme) == (preset, theme)

    capsys.readouterr()
    assert main([*args, "--out", "my lesson"]) == 0
    custom = capsys.readouterr()
    assert "render --playback 'my lesson/playback.json' --out build/script.mp4" in custom.err
    assert custom.out.strip() == str(Path("my lesson/playback.json"))
