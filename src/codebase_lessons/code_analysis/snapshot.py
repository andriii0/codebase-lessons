"""Read the author's selected regular files directly from Git's object database."""

import os
import re
import subprocess
from pathlib import Path, PureWindowsPath


# Repository-local variables reported by `git rev-parse --local-env-vars`.
_GIT_LOCAL_ENV_VARS = {
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
}


def _git(repo: Path, *args: str) -> bytes:
    env = os.environ.copy()
    for name in _GIT_LOCAL_ENV_VARS:
        env.pop(name, None)
    result = subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(repo), *args],
        capture_output=True,
        env=env,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout


def resolve_commit(repo: Path, revision: str) -> str:
    return _git(repo, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").decode("ascii").strip()


def read_snapshot(repo: Path, revision: str, files: list[str]) -> dict[str, list[str]]:
    algorithm = _git(repo, "rev-parse", "--show-object-format").strip()
    size = {b"sha1": 40, b"sha256": 64}.get(algorithm)
    if len(revision) != size or not re.fullmatch(r"[a-fA-F0-9]+", revision):
        raise ValueError("Supply the full Git commit ID for this repository.")
    if _git(repo, "cat-file", "-t", revision).strip() != b"commit":
        raise ValueError("Revision must identify a commit.")
    if not files or len(files) != len(set(files)):
        raise ValueError("Select one or more distinct repository-relative files.")
    for path in files:
        if (PureWindowsPath(path).drive or "\\" in path or "\x00" in path
                or any(part in {"", ".", ".."} for part in path.split("/"))):
            raise ValueError(f"Expected a repository-relative POSIX path: {path!r}")

    entries = _git(repo, "ls-tree", "-z", "--full-tree", revision, "--", *files)
    blobs = {}
    for entry in entries.split(b"\0"):
        if entry:
            info, raw_path = entry.split(b"\t", 1)
            mode, _, oid = info.split()
            if mode in {b"100644", b"100755"}:
                blobs[raw_path.decode("utf-8")] = oid.decode("ascii")

    sources = {}
    for path in files:
        if path not in blobs:
            raise ValueError(f"No regular file at {revision}:{path}")
        data = _git(repo, "cat-file", "blob", blobs[path])
        if b"\0" in data:
            raise ValueError(f"Expected a UTF-8 text file: {path}")
        try:
            content = data.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Expected a UTF-8 text file: {path}") from exc
        sources[path] = content.removesuffix("\n").split("\n") if content else []
    return sources
