import argparse
import os
import sys
from pathlib import Path

from .code_analysis.snapshot import read_snapshot, resolve_commit
from .course_publishing import CourseConfig, LessonSpec
from .generation_cli import add_preset, choose_preset


def _required(prompt: str) -> str:
    while not (value := input(prompt).strip()):
        print("Enter a value.")
    return value


def _select_files(repo: Path, revision: str) -> list[str]:
    files = []
    while True:
        if files:
            path = input("Another file (Enter to finish this lesson): ").strip()
            if not path:
                return files
        else:
            path = _required("Source file (relative to the repo root): ")
        path = Path(path).as_posix()
        if path in files:
            print("This file is already selected.")
            continue
        try:
            read_snapshot(repo, revision, [path])
        except ValueError as exc:
            print(exc)
            continue
        files.append(path)


def _create_config(repo: Path, revision: str, output: Path, args: argparse.Namespace) -> None:
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    commit = resolve_commit(repo, revision)
    print(f"Using commit {commit}")
    title = _required("Course title: ")
    lessons = []
    question = _required("Lesson 1 question: ")
    while question:
        files = _select_files(repo, commit)
        objective = input("Learning objective (Enter to use the question): ").strip()
        lessons.append(LessonSpec(
            id=f"lesson-{len(lessons) + 1}", question=question, files=files, objective=objective or None,
        ))
        question = input(f"Lesson {len(lessons) + 1} question (Enter to finish): ").strip()

    try:
        repo_path = Path(os.path.relpath(repo.resolve(), output.parent.resolve()))
    except ValueError:  # Windows paths on different drives have no relative path.
        repo_path = repo.resolve()
    config = CourseConfig(title=title, repo=repo_path.as_posix(), revision=commit, lessons=lessons)
    config.preset = args.preset or choose_preset()
    payload = config.model_dump_json(indent=2, exclude_none=True, exclude_unset=True) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    file = output.open("x", encoding="utf-8")
    try:
        with file:
            file.write(payload)
    except (OSError, KeyboardInterrupt):
        output.unlink(missing_ok=True)
        raise


def add_wizard_args(parser: argparse.ArgumentParser, config_flag: str) -> None:
    parser.add_argument("--repo", type=Path, required=True, help="Local Git repository")
    parser.add_argument("--revision", default="HEAD", help="Commit, branch or tag (default: HEAD)")
    parser.add_argument(config_flag, dest="config", type=Path, default=Path("course.json"),
                        help="New config path (default: course.json)")
    add_preset(parser)


def run_wizard(args: argparse.Namespace, command: str) -> bool:
    try:
        _create_config(args.repo, args.revision, args.config, args)
    except (EOFError, KeyboardInterrupt):
        print("\nCourse creation cancelled.", file=sys.stderr)
        return False
    except (OSError, ValueError) as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a build-course JSON config interactively.")
    add_wizard_args(parser, "--output")
    args = parser.parse_args(argv)
    if not run_wizard(args, "create-course-config"):
        return 1
    print(f"Saved {args.config}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
