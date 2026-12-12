import json
import subprocess
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest


@pytest.fixture(autouse=True)
def isolate_provider_settings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in (
        "OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_API_KEY",
        "FISH_API_KEY", "FISH_VOICE_ID", "FISH_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def snapshot_repo(tmp_path):
    repo = tmp_path / "paints"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args]).decode().strip()

    git("init", "--quiet")
    (repo / ".gitattributes").write_bytes(b"* -text\n")
    (repo / "paint.py").write_bytes(b"# swatches\r\n\r\nvalue = 'blue'\r\n")
    (repo / "empty.txt").write_bytes(b"")
    (repo / "odd[1].txt").write_bytes("rouge\u2028vert\n\n".encode())
    (repo / "binary.dat").write_bytes(b"\x00")
    (repo / "encoded.dat").write_bytes(b"\xff")
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
    revision = git("rev-parse", "HEAD")
    (repo / "paint.py").write_text("value = 'red'\n", encoding="utf-8")
    return repo, revision


@pytest.fixture
def model_server(monkeypatch):
    replies = deque()
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization"), body))
            message = {"content": json.dumps(replies.popleft())}
            response = {"choices": [{"finish_reason": "stop", "message": message}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield replies, requests
        finally:
            server.shutdown()
            thread.join()
