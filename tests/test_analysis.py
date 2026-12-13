import argparse
import json
from unittest.mock import patch

import pytest

from codebase_lessons.cli import _build_client, main
from codebase_lessons.code_analysis import analyze_code


def answer(start=2, end=3, path="paint.py"):
    return {"claims": [{"text": "The swatch is blue.", "citations": [
        {"path": path, "start_line": start, "end_line": end}
    ]}], "open_questions": []}


class FixedClient:
    model = "test"

    def __init__(self, draft):
        self.draft = draft

    def complete(self, messages, name, schema):
        return json.dumps(self.draft)


@pytest.mark.parametrize("draft", [
    answer(0, 1), answer(3, 2), answer(2, 4), answer(path="other.py"), answer(True, 1),
    {"claims": [{"text": "Blue.", "citations": []}], "open_questions": []},
    {"claims": [], "open_questions": []}, {"text": "Blue."},
])
def test_rejects_invalid_citations_and_claims(snapshot_repo, draft):
    with pytest.raises(ValueError):
        analyze_code(*snapshot_repo, "Which swatch?", ["paint.py"], FixedClient(draft))


def test_unanswered_question_is_valid(snapshot_repo):
    draft = {"claims": [], "open_questions": ["Who chose the swatch?"]}
    result = analyze_code(*snapshot_repo, "Who chose it?", ["paint.py"], FixedClient(draft))
    assert result.claims == [] and result.open_questions == draft["open_questions"]


@pytest.mark.parametrize("source", ["file", "env", "flag"])
def test_provider_settings_precedence(snapshot_repo, tmp_path, monkeypatch, source):
    repo, rev = snapshot_repo
    (tmp_path / ".env").write_text(
        "OPENAI_BASE_URL=https://file.test/v1\nOPENAI_MODEL=file\nOPENAI_API_KEY=file-fixture\n",
        encoding="utf-8",
    )
    if source in {"env", "flag"}:
        monkeypatch.setenv("OPENAI_BASE_URL", "https://env.test/v1")
        monkeypatch.setenv("OPENAI_MODEL", "env")
        monkeypatch.setenv("OPENAI_API_KEY", "env-fixture")
    flags = ["--model", "flag", "--base-url", "https://flag.test/v1"] if source == "flag" else []

    def complete(client, messages, name, schema):
        assert client.base_url == f"https://{source}.test/v1"
        assert client.model == source
        assert client.api_key == ("file-fixture" if source == "file" else "env-fixture")
        return json.dumps(answer())

    monkeypatch.setattr("codebase_lessons.cli.OpenAIClient.complete", complete)
    output = tmp_path / "answer.json"
    assert main(["analyze-code", "--repo", str(repo), "--revision", rev, "--question",
                 "Which swatch?", "--files", "paint.py", "--output", str(output), *flags]) == 0
    assert json.loads(output.read_bytes())["model"] == source


@pytest.mark.parametrize(("file_url", "selected_url", "expected_key"), [
    ("https://API.test/v1", "https://api.test:443/v2", "fixture"),
    ("http://api.test:80/v1", "http://api.test", "fixture"),
    ("https://api.test", "https://other.test", None),
    ("https://api.test", "http://api.test:443", None),
    ("https://api.test", "https://api.test:8443", None),
    (None, "https://api.test", None),
])
@pytest.mark.parametrize("override", ["flag", "env"])
def test_dotenv_key_origin(tmp_path, monkeypatch, file_url, selected_url, expected_key, override):
    settings = "OPENAI_API_KEY=fixture\n"
    if file_url is not None:
        settings += f"OPENAI_BASE_URL={file_url}\n"
    (tmp_path / ".env").write_text(settings, encoding="utf-8")
    args = argparse.Namespace(model="local", base_url=None, response_format="json_schema")
    if override == "flag":
        args.base_url = selected_url
    else:
        monkeypatch.setenv("OPENAI_BASE_URL", selected_url)
    client = _build_client(argparse.ArgumentParser(), args)
    assert client.base_url == selected_url
    assert client.api_key == expected_key


def test_dotenv_encoding_error(tmp_path, capsys):
    (tmp_path / ".env").write_bytes(b"OPENAI_MODEL=\xff\n")
    with pytest.raises(SystemExit) as exc:
        main(["build-course", "course.json"])
    assert exc.value.code == 2
    assert "Cannot read .env. Save the file as UTF-8." in capsys.readouterr().err


def test_dotenv_read_error(capsys):
    with patch("codebase_lessons.cli.dotenv_values", side_effect=PermissionError("Access denied")):
        with pytest.raises(SystemExit) as exc:
            main(["build-course", "course.json"])
    assert exc.value.code == 2
    assert "Cannot read .env: Access denied" in capsys.readouterr().err


@pytest.mark.parametrize("missing", ["OPENAI_BASE_URL", "OPENAI_MODEL"])
def test_requires_base_url_and_model(snapshot_repo, monkeypatch, missing):
    repo, rev = snapshot_repo
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.delenv(missing, raising=False)

    with pytest.raises(SystemExit) as exc:
        main(["analyze-code", "--repo", str(repo), "--revision", rev, "--question",
              "Which swatch?", "--files", "paint.py"])
    assert exc.value.code == 2


@pytest.mark.parametrize("destination", ["existing-directory", "missing/analysis.json"])
def test_invalid_destination_fails_before_generation(tmp_path, monkeypatch, destination):
    (tmp_path / "existing-directory").mkdir()

    def unexpected_call(*args):
        pytest.fail("Started analysis before checking the output destination")

    monkeypatch.setattr("codebase_lessons.cli.analyze_code", unexpected_call)
    args = ["analyze-code", "--repo", ".", "--revision", "0" * 40, "--question", "Which swatch?",
            "--files", "paint.py", "--model", "test", "--base-url", "http://localhost/v1",
            "--output", str(tmp_path / destination)]
    assert main(args) == 1
    assert list(tmp_path.iterdir()) == [tmp_path / "existing-directory"]


def test_cli_through_compatible_server(snapshot_repo, tmp_path, monkeypatch, model_server, capsys):
    repo, rev = snapshot_repo
    output = tmp_path / "answer.json"
    replies, requests = model_server
    replies.extend([answer(), answer(5, 6)])

    monkeypatch.setenv("OPENAI_MODEL", "swatches")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-key")
    args = ["analyze-code", "--repo", str(repo), "--revision", rev, "--files", "paint.py",
            "--question", "Which swatch?", "--output", str(output)]
    assert main(args) == 0
    report = capsys.readouterr()
    assert report.out.strip() == str(output)
    assert "Analysis complete" in report.err and "write-lesson-script --analysis" in report.err
    assert "fixture-key" not in report.err
    saved = output.read_bytes()
    before_failure = set(output.parent.iterdir())
    assert main([*args, "--response-format", "json_object"]) == 1
    assert output.read_bytes() == saved
    assert set(output.parent.iterdir()) == before_failure

    path, auth, body = requests[0]
    assert (path, auth, body["model"]) == ("/v1/chat/completions", "Bearer fixture-key", "swatches")
    wire = body["response_format"]["json_schema"]
    assert wire["strict"]
    definitions = wire["schema"]["$defs"]
    assert "minLength" not in definitions["DraftClaim"]["properties"]["text"]
    assert "minItems" not in definitions["DraftClaim"]["properties"]["citations"]
    assert "minimum" not in definitions["Citation"]["properties"]["start_line"]
    assert requests[1][2]["response_format"] == {"type": "json_object"}
    sources = json.loads(body["messages"][-1]["content"])["sources"]
    assert [s["path"] for s in sources] == ["paint.py"]
    assert [line["text"] for line in sources[0]["lines"]] == ["# swatches", "", "value = 'blue'"]
    analysis = json.loads(saved)
    assert (analysis["revision"], analysis["files"]) == (rev, ["paint.py"])
    assert analysis["claims"] == [{
        "id": "C1", "text": "The swatch is blue.", "citations": [{
            "path": "paint.py", "start_line": 2, "end_line": 3, "excerpt": "\nvalue = 'blue'"
        }],
    }]
