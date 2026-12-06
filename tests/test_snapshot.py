import os
import subprocess

import pytest

from codebase_lessons.code_analysis.snapshot import read_snapshot


def test_reads_literal_names_and_pinned_bytes(snapshot_repo):
    repo, rev = snapshot_repo
    assert read_snapshot(repo, rev, ["paint.py", "empty.txt", "odd[1].txt"]) == {
        "paint.py": ["# swatches", "", "value = 'blue'"],
        "empty.txt": [],
        "odd[1].txt": ["rouge\u2028vert", ""],
    }


@pytest.mark.parametrize(("name", "relative_path"), [
    ("GIT_DIR", ".git"),
    ("GIT_COMMON_DIR", ".git"),
    ("GIT_OBJECT_DIRECTORY", ".git/objects"),
])
def test_ignores_inherited_repository_location(snapshot_repo, tmp_path, monkeypatch, name, relative_path):
    repo, rev = snapshot_repo
    other = tmp_path / "other"
    subprocess.run(["git", "init", "--quiet", str(other)], check=True)
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    redirect = str(other / relative_path)
    monkeypatch.setenv(name, redirect)

    assert read_snapshot(repo, rev, ["paint.py"]) == {"paint.py": ["# swatches", "", "value = 'blue'"]}
    assert os.environ[name] == redirect


def test_ignores_inherited_alternate_objects(snapshot_repo, tmp_path, monkeypatch):
    repo, rev = snapshot_repo
    other = tmp_path / "other"
    subprocess.run(["git", "init", "--quiet", str(other)], check=True)
    monkeypatch.setenv("GIT_ALTERNATE_OBJECT_DIRECTORIES", str(repo / ".git" / "objects"))

    with pytest.raises(ValueError):
        read_snapshot(other, rev, ["paint.py"])


@pytest.mark.parametrize("files", [
    [], ["paint.py", "paint.py"], ["../paints/paint.py"], ["/paint.py"], ["./paint.py"],
    ["*.py"], ["missing.py"], ["binary.dat"], ["encoded.dat"], ["C:/paint.py"],
])
def test_rejects_bad_selection(snapshot_repo, files):
    with pytest.raises(ValueError):
        read_snapshot(*snapshot_repo, files)


def test_requires_full_commit(snapshot_repo):
    repo, rev = snapshot_repo
    blob = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD:paint.py"]).decode().strip()
    for invalid in ("HEAD", rev[:12], blob):
        with pytest.raises(ValueError):
            read_snapshot(repo, invalid, ["paint.py"])
