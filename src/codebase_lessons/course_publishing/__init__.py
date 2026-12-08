import os
import time
from collections.abc import Callable
from pathlib import Path
from shutil import rmtree
from typing import Annotated, Self
from uuid import uuid4

from pydantic import Field, StringConstraints, model_validator

from ..code_analysis import analyze_snapshot
from ..code_analysis.models import CodeAnalysis, Record, Text
from ..code_analysis.snapshot import read_snapshot
from ..lesson_scripts import LessonScript, write_lesson_script
from ..model_client import ChatClient

LessonId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)]
BuildId = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32}$")]
PathText = Annotated[str, Field(min_length=1)]


class LessonSpec(Record):
    id: LessonId
    question: Text
    files: list[PathText] = Field(min_length=1)
    objective: Text | None = None


class CourseConfig(Record):
    title: Text
    repo: PathText
    revision: str = Field(pattern=r"^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$")
    lessons: list[LessonSpec] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_lessons(self) -> Self:
        if len({lesson.id for lesson in self.lessons}) != len(self.lessons):
            raise ValueError("Lesson IDs must be unique.")
        return self


class LessonEntry(Record):
    id: LessonId
    title: Text


class Manifest(Record):
    build: BuildId
    title: Text
    revision: str
    lessons: list[LessonEntry] = Field(min_length=1)


def _manifest_io[T](operation: Callable[[], T]) -> T:
    # Windows readers and publishers can briefly deny each other access during replace.
    for delay in (0.02, 0.04, 0.06, 0.08, 0.10):
        try:
            return operation()
        except PermissionError:
            if os.name != "nt":
                raise
            time.sleep(delay)
    return operation()


def load_manifest(root: Path, build: str | None = None) -> Manifest:
    if build is None:
        data = _manifest_io((root / "current.json").read_bytes)
    else:
        data = (root / "builds" / build / "manifest.json").read_bytes()
    return Manifest.model_validate_json(data)


def load_published_course(root: Path) -> Manifest:
    current = load_manifest(root)
    if load_manifest(root, current.build) != current:
        raise ValueError(f"{root / 'current.json'} differs from the published build manifest.")
    return current


def load_lesson(root: Path, manifest: Manifest, entry: LessonEntry) -> LessonScript:
    path = root / "builds" / manifest.build / f"lesson-{entry.id}" / "lesson-script.json"
    return LessonScript.model_validate_json(path.read_bytes())


def _check_publish_target(current: Path) -> None:
    if not current.exists() and not current.is_symlink():
        return
    if current.is_symlink() or not current.is_file():
        raise ValueError(f"Expected a regular course manifest at {current}.")
    if os.name == "nt" and not os.access(current, os.W_OK):
        raise ValueError(f"Course manifest is read-only: {current}")
    try:
        load_published_course(current.parent)
    except (ValueError, FileNotFoundError) as exc:
        raise ValueError(f"Cannot replace {current}: no matching published build manifest.") from exc


def _publish_manifest(current: Path, manifest: Manifest, payload: str) -> None:
    pending = current.with_name(f".current-{manifest.build}.tmp")
    try:
        pending.write_text(payload, encoding="utf-8")
        _check_publish_target(current)
        _manifest_io(lambda: pending.replace(current))
    except BaseException:
        pending.unlink(missing_ok=True)
        raise


def build_course(config_path: Path, root: Path, client: ChatClient) -> Manifest:
    config = CourseConfig.model_validate_json(config_path.read_bytes())
    repo = config_path.parent / config.repo
    current = root / "current.json"
    _check_publish_target(current)
    if root.is_dir() and not os.access(root, os.W_OK):
        raise ValueError(f"Course directory is not writable: {root}")
    snapshots = {}
    for spec in config.lessons:
        selection = tuple(spec.files)
        if selection not in snapshots:
            try:
                snapshots[selection] = read_snapshot(repo, config.revision, spec.files)
            except (ValueError, OSError) as exc:
                raise ValueError(f"Lesson {spec.id}: {exc}") from exc
    build = uuid4().hex
    directory = root / "builds" / build
    directory.mkdir(parents=True)
    try:
        entries = []
        for spec in config.lessons:
            try:
                analysis = analyze_snapshot(snapshots[tuple(spec.files)], config.revision, spec.question, client)
                script = write_lesson_script(analysis, client, spec.objective)
                lesson_dir = directory / f"lesson-{spec.id}"
                lesson_dir.mkdir()
                analysis_path = lesson_dir / "code-analysis.json"
                analysis_path.write_text(analysis.model_dump_json(indent=2), encoding="utf-8")
                CodeAnalysis.model_validate_json(analysis_path.read_bytes())
                script_path = lesson_dir / "lesson-script.json"
                script_path.write_text(script.model_dump_json(indent=2), encoding="utf-8")
                saved = LessonScript.model_validate_json(script_path.read_bytes())
            except (ValueError, OSError) as exc:
                raise ValueError(f"Lesson {spec.id}: {exc}") from exc
            entries.append(LessonEntry(id=spec.id, title=saved.title))
        manifest = Manifest(build=build, title=config.title, revision=config.revision.lower(), lessons=entries)
        payload = manifest.model_dump_json(indent=2)
        (directory / "manifest.json").write_text(payload, encoding="utf-8")
    except BaseException:
        rmtree(directory)
        raise
    try:
        _publish_manifest(current, manifest, payload)
    except (ValueError, OSError):
        rmtree(directory)
        raise
    return manifest
