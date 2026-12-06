import argparse
import os
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile

from .code_analysis import analyze_code
from .code_analysis.models import CodeAnalysis
from .lesson_scripts import write_lesson_script
from .model_client import OpenAIClient


def _add_provider_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL"))
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL"))
    parser.add_argument(
        "--response-format",
        choices=("json_schema", "json_object"),
        default="json_schema",
        help="JSON mode supported by the model server",
    )


def _build_client(parser: argparse.ArgumentParser, args: argparse.Namespace) -> OpenAIClient:
    if not args.base_url:
        parser.error("Set --base-url or OPENAI_BASE_URL.")
    if not args.model:
        parser.error("Set --model or OPENAI_MODEL.")
    return OpenAIClient(
        args.base_url,
        args.model,
        os.environ.get("OPENAI_API_KEY"),
        args.response_format,
    )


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

    args = parser.parse_args(argv)
    subparser = analyze if args.command == "analyze-code" else write_script
    client = _build_client(subparser, args)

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
