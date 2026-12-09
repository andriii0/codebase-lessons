import argparse
import os
import sqlite3
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from dotenv import dotenv_values

from .code_analysis import analyze_code
from .code_analysis.models import CodeAnalysis
from .course_publishing import build_course
from .lesson_scripts import write_lesson_script
from .model_client import OpenAIClient


def _add_provider_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model")
    parser.add_argument("--base-url")
    parser.add_argument(
        "--response-format",
        choices=("json_schema", "json_object"),
        default="json_schema",
        help="JSON mode supported by the model server",
    )


def _http_origin(url: str) -> tuple[str, str, int] | None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        return None
    if port is None:
        port = 443 if parts.scheme == "https" else 80
    return parts.scheme, parts.hostname, port


def _build_client(parser: argparse.ArgumentParser, args: argparse.Namespace) -> OpenAIClient:
    try:
        file_settings = dotenv_values(".env", encoding="utf-8-sig")
    except UnicodeDecodeError:
        parser.error("Cannot read .env. Save the file as UTF-8.")
    except OSError as exc:
        parser.error(f"Cannot read .env: {exc}")
    settings = {**file_settings, **os.environ}
    base_url = args.base_url if args.base_url is not None else settings.get("OPENAI_BASE_URL")
    model = args.model if args.model is not None else settings.get("OPENAI_MODEL")
    if not base_url:
        parser.error("Set --base-url or OPENAI_BASE_URL.")
    if not model:
        parser.error("Set --model or OPENAI_MODEL.")
    api_key = os.environ.get("OPENAI_API_KEY")
    file_url = file_settings.get("OPENAI_BASE_URL")
    if api_key is None and file_url:
        origin = _http_origin(file_url)
        if origin is not None and origin == _http_origin(base_url):
            api_key = file_settings.get("OPENAI_API_KEY")
    return OpenAIClient(base_url, model, api_key, args.response_format)


def _write_json_atomic(command: str, output: Path, produce_json: Callable[[], str]) -> int:
    tmp = None
    try:
        if output.exists() and not output.is_file():
            raise ValueError(f"Expected an output file: {output}")
        if os.name == "nt" and output.exists() and not os.access(output, os.W_OK):
            raise ValueError(f"Output file is read-only: {output}")
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, delete=False
        ) as out:
            tmp = Path(out.name)
            out.write(produce_json() + "\n")
        tmp.replace(output)
        tmp = None
    except (ValueError, OSError) as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        return 1
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    print(output)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codebase-lessons")
    commands = parser.add_subparsers(dest="command", required=True)

    analyze = commands.add_parser(
        "analyze-code", help="Answer a question with cited source excerpts"
    )
    analyze.add_argument("--repo", type=Path, required=True)
    analyze.add_argument("--revision", required=True, help="Full Git commit ID")
    analyze.add_argument("--question", required=True)
    analyze.add_argument("--files", nargs="+", required=True, metavar="PATH")
    _add_provider_args(analyze)
    analyze.add_argument("--output", type=Path, default=Path("code-analysis.json"))

    write_script = commands.add_parser(
        "write-lesson-script", help="Generate a cited lesson script from a code analysis"
    )
    write_script.add_argument("--analysis", type=Path, required=True, help="Path to code-analysis.json")
    write_script.add_argument("--objective", help="Learning objective (defaults to analysis question)")
    _add_provider_args(write_script)
    write_script.add_argument("--output", type=Path, default=Path("lesson-script.json"))

    build = commands.add_parser("build-course", help="Build and publish a course from a JSON config")
    build.add_argument("config", type=Path)
    build.add_argument("--output", type=Path, default=Path("build/course"))
    _add_provider_args(build)

    serve = commands.add_parser("serve-course", help="Serve a published course and reader progress")
    serve.add_argument("course_dir", type=Path)
    serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.command == "serve-course":
        import uvicorn
        from .api import create_app

        if not 0 < args.port < 65536:
            serve.error("Port must be between 1 and 65535.")
        try:
            uvicorn.run(create_app(args.course_dir), host="127.0.0.1", port=args.port)
        except (ValueError, OSError, sqlite3.Error) as exc:
            print(f"serve-course: {exc}", file=sys.stderr)
            return 1
        return 0

    subparser = commands.choices[args.command]
    client = _build_client(subparser, args)
    if args.command == "build-course":
        client.max_attempts = 3
        try:
            manifest = build_course(args.config, args.output, client)
        except (ValueError, OSError) as exc:
            print(f"build-course: {exc}", file=sys.stderr)
            return 1
        print(f"Published {len(manifest.lessons)} lessons to {args.output} ({manifest.build})")
        return 0

    if args.command == "analyze-code":
        return _write_json_atomic(
            "analyze-code",
            args.output,
            lambda: analyze_code(
                args.repo, args.revision, args.question, args.files, client
            ).model_dump_json(indent=2),
        )

    def _produce_lesson_script() -> str:
        if args.output.exists() and args.analysis.samefile(args.output):
            raise ValueError("--output must be a different file from --analysis.")
        analysis = CodeAnalysis.model_validate_json(args.analysis.read_text(encoding="utf-8"))
        return write_lesson_script(analysis, client, objective=args.objective).model_dump_json(indent=2)

    return _write_json_atomic("write-lesson-script", args.output, _produce_lesson_script)


if __name__ == "__main__":
    sys.exit(main())
