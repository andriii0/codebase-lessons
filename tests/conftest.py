import subprocess

import pytest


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
