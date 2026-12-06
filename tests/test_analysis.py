import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from codebase_lessons.cli import main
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


def test_reads_provider_configuration_from_environment(snapshot_repo, tmp_path, monkeypatch):
    repo, rev = snapshot_repo
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "env-fixture")

    def complete(client, messages, name, schema):
        assert client.base_url == "https://example.test/v1"
        assert client.model == "test-model"
        assert client.api_key == "env-fixture"
        return json.dumps(answer())

    monkeypatch.setattr("codebase_lessons.cli.OpenAIClient.complete", complete)
    output = tmp_path / "answer.json"
    assert main(["analyze-code", "--repo", str(repo), "--revision", rev, "--question",
                 "Which swatch?", "--files", "paint.py", "--output", str(output)]) == 0
    assert json.loads(output.read_bytes())["model"] == "test-model"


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


def test_cli_through_compatible_server(snapshot_repo, tmp_path, monkeypatch):
    repo, rev = snapshot_repo
    output = tmp_path / "answer.json"
    requests = []
    replies = iter([answer(), answer(5, 6)])

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization"), body))
            response = {"choices": [{"finish_reason": "stop", "message": {
                "content": json.dumps(next(replies))
            }}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        monkeypatch.setenv("OPENAI_MODEL", "swatches")
        monkeypatch.setenv("OPENAI_API_KEY", "fixture-key")
        args = ["analyze-code", "--repo", str(repo), "--revision", rev, "--files", "paint.py",
                "--question", "Which swatch?", "--output", str(output)]
        try:
            assert main(args) == 0
            saved = output.read_bytes()
            before_failure = set(output.parent.iterdir())
            assert main([*args, "--response-format", "json_object"]) == 1
            assert output.read_bytes() == saved
            assert set(output.parent.iterdir()) == before_failure
        finally:
            server.shutdown()
            thread.join()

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
