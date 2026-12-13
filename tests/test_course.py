import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from http.cookiejar import CookieJar
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

import pytest

from codebase_lessons.cli import main
from codebase_lessons.course_config_cli import main as create_config
from codebase_lessons.course_publishing import CourseConfig, build_course, load_manifest
from codebase_lessons.learner_feed import ReaderStore
from codebase_lessons.model_client import OpenAIClient


def model_replies(lesson_id):
    claim = {"text": "The swatch is blue.", "citations": [{"path": "paint.py", "start_line": 3, "end_line": 3}]}
    draft = {
        "title": lesson_id,
        "scenes": [{"cue": "color", "narration": "[calm] The swatch is <emphasis>blue</emphasis>.", "visual_type": "code_trace",
                    "visible_values": ["blue"], "claim_ids": ["C1"]}],
        "worked_example": {"prompt": "Read the swatch.", "steps": ["Read value."],
                           "outcome": "blue", "claim_ids": ["C1"]},
        "clarification_topics": [
            {"label": label, "prompt": label, "claim_ids": ["C1"]} for label in ("Source", "Value")
        ],
    }
    return [{"claims": [claim], "open_questions": []}, draft]


@contextmanager
def serve(root):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [sys.executable, "-m", "codebase_lessons.cli", "serve-course", str(root), "--port", str(port)],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    try:
        deadline = time.monotonic() + 15
        while True:
            if process.poll() is not None:
                pytest.fail(process.stderr.read())
            try:
                with urlopen(url + "/openapi.json", timeout=1):
                    break
            except (URLError, TimeoutError):
                if time.monotonic() >= deadline:
                    pytest.fail("Course server did not start")
                time.sleep(0.05)
        yield url
    finally:
        if process.poll() is None:
            process.terminate()
        process.communicate(timeout=10)


def test_interactive_config_builds_course(snapshot_repo, tmp_path, model_server, monkeypatch):
    repo, revision = snapshot_repo
    config_path = tmp_path / "course specs" / "course.json"
    answers = iter([
        "Colours", "What value is saved?", "missing.py", "paint.py", "odd[1].txt", "", "",
        "Where does it come from?", "paint.py", "", "Find the source", "", "",
    ])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    subprocess.run(["git", "-C", str(repo), "tag", "pilot"], check=True)
    assert create_config(["--repo", str(repo), "--revision", "pilot", "--output", str(config_path)]) == 0
    config = CourseConfig.model_validate_json(config_path.read_bytes())
    assert config.preset == "microlearning"
    assert config.revision == revision
    assert (config_path.parent / config.repo).resolve() == repo
    first, second = config.lessons
    assert first.files == ["paint.py", "odd[1].txt"] and first.objective is None
    assert second.objective == "Find the source"

    replies, requests = model_server
    assert not requests
    for spec in config.lessons:
        replies.extend(model_replies(spec.id))
    root = tmp_path / "built"
    assert main(["build-course", str(config_path), "--model", "test", "--output", str(root)]) == 0
    assert [entry.id for entry in load_manifest(root).lessons] == ["lesson-1", "lesson-2"]


def test_create_course_saves_config_and_publishes(snapshot_repo, model_server, monkeypatch, capsys):
    repo, revision = snapshot_repo
    replies, requests = model_server
    replies.extend(model_replies("Paint"))
    monkeypatch.setattr("builtins.input", Mock(side_effect=[
        "Colours", "Which colour?", "paint.py", "", "Find the colour", "", "2",
    ]))
    assert main(["create-course", "--repo", str(repo), "--model", "test"]) == 0
    config = CourseConfig.model_validate_json(Path("course.json").read_bytes())
    assert config.revision == revision and config.preset == "shorts"
    root = Path("build/course")
    manifest = load_manifest(root)
    assert len(requests) == 2 and "Lesson format: shorts" in requests[1][2]["messages"][0]["content"]
    lesson = root / "builds" / manifest.build / "lesson-lesson-1"
    assert (lesson / "code-analysis.json").is_file()
    assert json.loads((lesson / "lesson-script.json").read_bytes())["objective"] == "Find the colour"
    assert "narrate --lesson lesson-1" in capsys.readouterr().err


def test_course_repairs_oversized_hook_without_repeating_analysis(snapshot_repo, model_server, monkeypatch, capsys):
    repo, _ = snapshot_repo
    replies, requests = model_server
    analysis, draft = model_replies("Paint")
    hook = draft["scenes"][0]
    hook.update(visual_type="hook", visible_values=["Paint", "One swatch", "Which colour?"],
                narration="One swatch. Which colour?")
    values = ["One swatch", "Which colour?"]
    replies.extend([analysis, draft, {"visible_values": [values]}])
    monkeypatch.setattr("builtins.input", Mock(side_effect=[
        "Colours", "Which colour?", "paint.py", "", "Find the colour", "", "1",
    ]))

    assert main(["create-course", "--repo", str(repo), "--model", "test"]) == 0
    assert "Correcting" in capsys.readouterr().err
    assert [body["response_format"]["json_schema"]["name"] for _, _, body in requests] == [
        "code_analysis", "lesson_script", "visual_corrections",
    ]
    prompt = requests[-1][2]["messages"][-1]["content"]
    assert "hook expects 1 to 2" in prompt and "Which colour?" in prompt
    assert draft["worked_example"]["prompt"] not in prompt
    root = Path("build/course")
    lesson = root / "builds" / load_manifest(root).build / "lesson-lesson-1"
    saved = json.loads((lesson / "lesson-script.json").read_bytes())
    assert saved["scenes"] == [dict(hook, id="S1", visible_values=values)]


def test_create_course_keeps_config_on_failure(snapshot_repo, model_server, monkeypatch, capsys):
    repo, _ = snapshot_repo
    replies, requests = model_server
    replies.append({"claims": [], "open_questions": ["Unknown"]})
    prompt = Mock(side_effect=["Colours", "Which colour?", "paint.py", "", "", ""])
    monkeypatch.setattr("builtins.input", prompt)
    config = Path("saved specs/course.json")
    root = Path("new course")
    args = ["create-course", "--repo", str(repo), "--model", "test", "--preset", "beginner",
            "--config", str(config), "--output", str(root)]
    assert main(args) == 1
    assert len(requests) == 1 and not (root / "current.json").exists()
    assert "build-course 'saved specs/course.json' --output 'new course'" in capsys.readouterr().err
    saved = config.read_bytes()
    assert CourseConfig.model_validate_json(saved).preset == "beginner"
    prompt.reset_mock()
    assert main(args) == 1
    prompt.assert_not_called()
    assert config.read_bytes() == saved and len(requests) == 1
    replies.extend(model_replies("Paint"))
    assert main(["build-course", str(config), "--model", "test", "--output", str(root)]) == 0
    assert load_manifest(root).lessons[0].title == "Paint"


def test_create_course_cancels_before_generation(snapshot_repo, model_server, monkeypatch):
    repo, _ = snapshot_repo
    _, requests = model_server
    monkeypatch.setattr("builtins.input", Mock(side_effect=KeyboardInterrupt))
    args = ["create-course", "--repo", str(repo), "--model", "test"]
    assert main(args) == 1
    with pytest.raises(SystemExit) as exc:
        main([*args, "--config", "build/course/current.json"])
    assert exc.value.code == 2
    assert not Path("course.json").exists() and not Path("build").exists() and not requests


def test_interactive_config_preserves_output_on_cancel_or_collision(snapshot_repo, tmp_path, monkeypatch):
    repo, _ = snapshot_repo
    monkeypatch.chdir(tmp_path)
    prompt = Mock(side_effect=EOFError)
    monkeypatch.setattr("builtins.input", prompt)
    assert create_config(["--repo", str(repo)]) == 1
    path = tmp_path / "course.json"
    assert not path.exists()
    path.write_text("original", encoding="utf-8")
    prompt.reset_mock()
    assert create_config(["--repo", str(repo)]) == 1
    prompt.assert_not_called()
    assert path.read_text(encoding="utf-8") == "original"


def test_preset_menu_and_invalid_options(capsys):
    assert main(["presets"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[1] for line in lines] == ["microlearning", "shorts", "beginner", "deep-dive"]
    assert "9:16" in lines[1]
    for args in (["--preset", "custom"], ["--language", "en"], ["--speed", "1.5"]):
        with pytest.raises(SystemExit) as exc:
            main(["build-course", "course.json", *args])
        assert exc.value.code == 2


@pytest.mark.parametrize(("choices", "flags", "expected"), [
    (["5", "2"], [], "shorts"),
    (["Beginner"], [], "beginner"),
    ([], ["--preset", "deep-dive"], "deep-dive"),
    ([KeyboardInterrupt()], [], None),
])
def test_config_preset(snapshot_repo, monkeypatch, choices, flags, expected):
    repo, _ = snapshot_repo
    prompt = Mock(side_effect=["Colours", "Which colour?", "paint.py", "", "", "", *choices])
    monkeypatch.setattr("builtins.input", prompt)
    status = create_config(["--repo", str(repo), *flags])
    path = Path("course.json")
    if expected is None:
        assert status == 1 and not path.exists()
    else:
        assert status == 0
        assert json.loads(path.read_bytes())["preset"] == expected


def test_preset_reuses_analysis_only_and_checks_saved_files(snapshot_repo, model_server, capsys):
    repo, revision = snapshot_repo
    replies, requests = model_server
    config = Path("course.json")
    spec = {"id": "paint", "files": ["paint.py"], "question": "What colour?"}
    config.write_text(json.dumps({"title": "Paint", "revision": revision, "repo": repo.name,
                                  "preset": "beginner", "lessons": [spec]}))
    root = Path("build/course")
    args = ["build-course", str(config), "--model", "test"]

    def current_script():
        return root / "builds" / load_manifest(root).build / "lesson-paint" / "lesson-script.json"

    replies.extend(model_replies("Paint"))
    assert main(args) == 0
    created = capsys.readouterr().err
    assert "[1/1] paint" in created and "Analysis   Generating" in created
    assert "codebase-lessons narrate --lesson paint" in created
    original = current_script()
    assert json.loads(original.read_bytes())["preset"] == "beginner"
    assert main(args) == 0
    assert len(requests) == 2
    assert current_script() != original
    reused = capsys.readouterr().err
    assert "Analysis   Cached" in reused and "Script     Cached" in reused

    args.extend(["--preset", "shorts"])
    replies.append(model_replies("Short")[1])
    assert main(args) == 0
    assert len(requests) == 3
    changed = capsys.readouterr().err
    assert "Analysis   Cached" in changed and "Script     Generating" in changed
    assert "Lesson format: shorts" in requests[-1][2]["messages"][0]["content"]
    assert json.loads(current_script().read_bytes())["preset"] == "shorts"
    assert json.loads(original.read_bytes())["preset"] == "beginner"
    assert json.loads(config.read_bytes())["preset"] == "beginner"

    current_script().write_bytes(b"corrupt")
    replies.append(model_replies("Rebuilt")[1])
    assert main(args) == 0
    assert len(requests) == 4
    assert json.loads(current_script().read_bytes())["title"] == "Rebuilt"

    replies.extend(model_replies("Fresh"))
    assert main([*args, "--fresh"]) == 0
    assert len(requests) == 6


def test_build_progress_uses_custom_course_directory(snapshot_repo, model_server, capsys):
    repo, revision = snapshot_repo
    replies, requests = model_server
    replies.extend(model_replies("Paint"))
    Path("course.json").write_text(json.dumps({
        "title": "Paint", "revision": revision, "repo": repo.name,
        "lessons": [{"id": "paint", "files": ["paint.py"], "question": "What colour?"}],
    }))
    assert main(["build-course", "course.json", "--model", "test", "--output", "my course"]) == 0
    result = capsys.readouterr()
    assert "narrate --lesson paint --course 'my course'" in result.err
    assert len(requests) == 2


def test_course_cli_publication_and_resume(snapshot_repo, tmp_path, model_server, monkeypatch):
    repo, rev = snapshot_repo
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    replies, requests = model_server
    pilot = Path(__file__).resolve().parents[1] / "examples" / "sue-course.json"
    config = json.loads(pilot.read_bytes())
    ids = [lesson["id"] for lesson in config["lessons"]]
    assert ids == ["level-assessment", "capacity-selection", "gpu-cost"]
    config.update(repo=repo.name, revision=rev)
    for spec in config["lessons"]:
        spec["files"] = ["paint.py"]
        replies.extend(model_replies(spec["id"]))
    path = tmp_path / "course.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    root = tmp_path / "published"
    args = ["build-course", str(path), "--output", str(root), "--fresh"]
    assert main(args) == 0
    assert len(requests) == 6
    current = (root / "current.json").read_bytes()
    reader = build_opener(HTTPCookieProcessor(CookieJar()))
    other = build_opener(HTTPCookieProcessor(CookieJar()))

    def get(client, url):
        with client.open(url, timeout=5) as response:
            return json.load(response)

    def put(url):
        with reader.open(Request(url, method="PUT"), timeout=5) as response:
            assert response.status == 204

    with serve(root) as url:
        feed = get(reader, url + "/feed")
        assert feed["position"] == ids[0]
        assert [entry["id"] for entry in feed["course"]["lessons"]] == ids
        for lesson_id in ids:
            lesson = get(reader, url + "/lessons/" + lesson_id)
            assert lesson["title"] == lesson_id
            assert lesson["scenes"][0]["narration"] == "The swatch is blue."
        for _ in range(2):
            put(url + "/position/" + ids[1])
            put(url + "/understood/" + ids[0])
        for route, method in [("lessons", "GET"), ("position", "PUT"), ("understood", "PUT")]:
            for client, expected in [(reader, 404), (other, 401)]:
                with pytest.raises(HTTPError) as error:
                    client.open(Request(f"{url}/{route}/missing", method=method), timeout=5)
                assert error.value.code == expected
        fresh = get(other, url + "/feed")
        assert (fresh["position"], fresh["understood"]) == (ids[0], [])
        for lesson_id in ids[:2]:
            replies.extend(model_replies(lesson_id))
        replies.extend([model_replies(ids[2])[0], {"invalid": True}])
        assert main(args) == 1
        assert (root / "current.json").read_bytes() == current
        assert len(list((root / "builds").iterdir())) == 1
        assert get(reader, url + "/lessons/" + ids[2])["title"] == ids[2]

    with serve(root) as url:
        restored = get(reader, url + "/feed")
        assert restored["position"] == ids[1]
        assert restored["understood"] == [ids[0]]
        for lesson_id in ids:
            replies.extend(model_replies(lesson_id + " revised"))
        assert main(args) == 0
        assert get(reader, url + "/feed") == restored
        assert get(reader, url + "/lessons/" + ids[0])["title"] == ids[0]
        new_reader = build_opener(HTTPCookieProcessor(CookieJar()))
        assert get(new_reader, url + "/feed")["course"]["build"] != restored["course"]["build"]
        assert get(new_reader, url + "/lessons/" + ids[0])["title"] == ids[0] + " revised"


@pytest.mark.parametrize("ids", [["same", "same"], ["../outside"], ["MixedCase"]])
def test_config_rejects_bad_lesson_ids(ids):
    with pytest.raises(ValueError):
        CourseConfig(title="Pilot", revision="a" * 40, repo="repo",
                     lessons=[{"id": item, "question": "Q?", "files": ["paint.py"]} for item in ids])


def test_cookie_name_is_specific_to_reader_database(tmp_path):
    first = tmp_path / "first.sqlite3"
    name = ReaderStore(first).cookie_name
    assert ReaderStore(first).cookie_name == name
    assert ReaderStore(tmp_path / "second.sqlite3").cookie_name != name


@pytest.mark.parametrize("status,expected_calls", [(429, 3), (503, 3), (401, 1)])
def test_batch_retry_limits(status, expected_calls):
    client = OpenAIClient("https://example.test/v1", "test", max_attempts=3)
    with patch("codebase_lessons.model_client.build_opener") as opener, patch("codebase_lessons.model_client.time.sleep") as sleep:
        request = opener.return_value.open
        request.side_effect = [HTTPError(client.base_url, status, "", {}, BytesIO(b"")) for _ in range(3)]
        with pytest.raises(ValueError, match=f"HTTP {status}"):
            client.complete([], "test", {})
        assert request.call_count == expected_calls
        assert sleep.call_count == expected_calls - 1


@pytest.mark.parametrize("failure", ["missing-source", "foreign-manifest", "directory-manifest"])
def test_invalid_build_fails_before_first_model_request(snapshot_repo, tmp_path, failure):
    repo, revision = snapshot_repo
    root = tmp_path / "course"
    root.mkdir()
    current = root / "current.json"
    files = ["paint.py"]
    if failure == "foreign-manifest":
        current.write_bytes(b'{"unrelated": true}')
    elif failure == "directory-manifest":
        current.mkdir()
    else:
        files = ["absent.py"]
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "repo": repo.name, "revision": revision, "title": "Pilot",
        "lessons": [{"id": "one", "question": "First?", "files": ["paint.py"]},
                    {"id": "two", "question": "Second?", "files": files}],
    }), encoding="utf-8")
    client = Mock()
    with pytest.raises(ValueError, match="Lesson two|current.json"):
        build_course(path, root, client)
    client.complete.assert_not_called()
    assert not (root / "builds").exists()
    if failure == "foreign-manifest":
        assert current.read_bytes() == b'{"unrelated": true}'


def test_course_paths_are_literal():
    config = CourseConfig(repo=" paints", title="Pilot", revision="a" * 40,
                          lessons=[{"id": "one", "question": "Which file?", "files": [" paint.py", "paint.py "]}])
    assert config.repo == " paints"
    assert config.lessons[0].files == [" paint.py", "paint.py "]


def test_build_cli_reports_manifest_read_error(tmp_path, capsys):
    root = tmp_path / "course"
    write_manifest(root)
    config = tmp_path / "config.json"
    config.write_text(json.dumps({
        "repo": ".", "revision": "b" * 40, "title": "Pilot",
        "lessons": [{"id": "one", "question": "Which file?", "files": ["paint.py"]}],
    }), encoding="utf-8")
    denied = PermissionError(13, "Permission denied", str(root / "current.json"))
    with patch("codebase_lessons.course_publishing.load_published_course", side_effect=denied):
        assert main(["build-course", str(config), "--output", str(root),
                     "--model", "test", "--base-url", "http://localhost/v1"]) == 1
    assert capsys.readouterr().err.strip() == f"build-course: {denied}"


def write_manifest(root):
    build = "a" * 32
    path = root / "builds" / build / "manifest.json"
    path.parent.mkdir(parents=True)
    data = json.dumps({"build": build, "title": "Pilot", "revision": "b" * 40,
                       "lessons": [{"id": "one", "title": "One"}]}).encode()
    path.write_bytes(data)
    (root / "current.json").write_bytes(data)
    return path


@pytest.mark.parametrize("missing", ["manifest", "lesson"])
def test_serve_rejects_incomplete_course_before_registering_readers(tmp_path, missing, capsys):
    manifest_path = write_manifest(tmp_path)
    if missing == "manifest":
        manifest_path.unlink()
    assert main(["serve-course", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert "serve-course:" in error
    assert ("manifest.json" if missing == "manifest" else "lesson-script.json") in error
    assert not (tmp_path / "readers.sqlite3").exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows manifest replacement sharing rules")
def test_read_retries_transient_windows_permission_error(tmp_path):
    manifest = write_manifest(tmp_path).read_bytes()
    with patch.object(Path, "read_bytes", side_effect=[PermissionError(13, "Permission denied"), manifest]):
        assert load_manifest(tmp_path).title == "Pilot"


@pytest.mark.parametrize(("retry_after", "delay"), [
    ("4", 4), ("Thu, 01 Jan 1970 00:01:44 GMT", 4), ("invalid", 1), ("120", None),
])
def test_retry_after_controls_next_request(retry_after, delay):
    client = OpenAIClient("https://example.test/v1", "test", max_attempts=3)
    error = HTTPError(client.base_url, 429, "", {"Retry-After": retry_after}, BytesIO())
    ok = BytesIO(b'{"choices":[{"finish_reason":"stop","message":{"content":"ok"}}]}')
    with patch("codebase_lessons.model_client.build_opener") as opener, patch("time.sleep") as sleep, patch("time.time", return_value=100):
        request = opener.return_value.open
        request.side_effect = [error, ok]
        if delay is None:
            with pytest.raises(ValueError, match="Retry-After exceeds"):
                client.complete([], "test", {})
            sleep.assert_not_called()
            assert request.call_count == 1
        else:
            assert client.complete([], "test", {}) == "ok"
            sleep.assert_called_once_with(delay)
            assert request.call_count == 2
