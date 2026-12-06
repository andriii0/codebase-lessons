import argparse
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .code_analysis import analyze_code
from .model_client import OpenAIClient


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codebase-lessons")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze-code", help="Answer a question with cited source excerpts")
    analyze.add_argument("--repo", type=Path, required=True)
    analyze.add_argument("--revision", required=True, help="Full Git commit ID")
    analyze.add_argument("--question", required=True)
    analyze.add_argument("--files", nargs="+", required=True, metavar="PATH")
    analyze.add_argument("--model", default=os.environ.get("OPENAI_MODEL"))
    analyze.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL"))
    analyze.add_argument("--response-format", choices=("json_schema", "json_object"),
                         default="json_schema", help="JSON mode supported by the model server")
    analyze.add_argument("--output", type=Path, default=Path("code-analysis.json"))
    args = parser.parse_args(argv)
    if not args.base_url:
        analyze.error("Set --base-url or OPENAI_BASE_URL.")
    if not args.model:
        analyze.error("Set --model or OPENAI_MODEL.")
    api_key = os.environ.get("OPENAI_API_KEY")

    client = OpenAIClient(args.base_url, args.model, api_key, args.response_format)
    tmp = None
    try:
        if args.output.exists() and not args.output.is_file():
            raise ValueError(f"Expected an output file: {args.output}")
        if os.name == "nt" and args.output.exists() and not os.access(args.output, os.W_OK):
            raise ValueError(f"Output file is read-only: {args.output}")
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                delete=False) as out:
            tmp = Path(out.name)
            analysis = analyze_code(args.repo, args.revision, args.question, args.files, client)
            out.write(analysis.model_dump_json(indent=2) + "\n")
        tmp.replace(args.output)
        tmp = None
    except (ValueError, OSError) as exc:
        print(f"analyze-code: {exc}", file=sys.stderr)
        return 1
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    print(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
