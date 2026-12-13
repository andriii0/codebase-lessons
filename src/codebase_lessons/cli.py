import argparse
import os
import shlex
import sqlite3
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from dotenv import dotenv_values

from .code_analysis import analyze_code
from .code_analysis.models import CodeAnalysis, Record
from .course_config_cli import add_wizard_args, run_wizard
from .course_publishing import build_course, load_lesson, load_published_course
from .generation import DEFAULT_PRESET
from .generation_cli import add_preset, list_presets
from .lesson_audio import SETTINGS, FishAudio, narrate_lesson, write_clip
from .lesson_scripts import LessonScript, write_lesson_script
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


def _read_env(parser: argparse.ArgumentParser) -> dict[str, str | None]:
    try:
        return dotenv_values(".env", encoding="utf-8-sig")
    except UnicodeDecodeError:
        parser.error("Cannot read .env. Save the file as UTF-8.")
    except OSError as exc:
        parser.error(f"Cannot read .env: {exc}")


def _build_client(parser: argparse.ArgumentParser, args: argparse.Namespace) -> OpenAIClient:
    file_settings = _read_env(parser)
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


def _progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _result(value: str | Path) -> None:
    # Interactive users already see the result in the progress summary.
    if not (sys.stdout.isatty() and sys.stderr.isatty()):
        print(value)


def _clock(seconds: float) -> str:
    minutes, rest = divmod(round(seconds * 100), 6000)
    return f"{minutes:02}:{rest // 100:02}.{rest % 100:02}"


def _next(*args: str | Path) -> None:
    def quote(arg: str | Path) -> str:
        value = arg.as_posix() if isinstance(arg, Path) else arg
        if os.name == "nt" and shlex.quote(value) != value:
            return "'" + value.replace("'", "''") + "'"
        return shlex.quote(value)

    command = " ".join(quote(arg) for arg in args)
    _progress(f"Next               codebase-lessons {command}")


def _write_json_atomic[T: Record](output: Path, produce: Callable[[], T]) -> T:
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
            result = produce()
            out.write(result.model_dump_json(indent=2) + "\n")
        tmp.replace(output)
        tmp = None
        return result
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def _narrate(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    settings = {**_read_env(parser), **os.environ}
    try:
        fish = FishAudio(
            api_key=(settings.get("FISH_API_KEY") or "").strip(),
            voice_id=(settings.get("FISH_VOICE_ID") or "").strip(),
            model=(settings.get("FISH_MODEL") or "").strip() or SETTINGS["default_model"],
        )
        if args.text is not None or args.file is not None:
            output = args.output or Path("speech.wav")
            if args.file and args.file.resolve() == output.resolve():
                raise ValueError("Input and output must use different paths.")
            text = args.file.read_text(encoding="utf-8-sig") if args.file else args.text
            _progress(f"Generating speech with Fish Audio ({fish.model})...")
            duration = write_clip(fish, fish.payload(text), output)
            _progress(f"Audio saved        {output}  ({duration:.2f} s)")
            _result(f"{output} ({duration:.2f} s)")
            return 0

        directory = args.output or Path("web/public/narration")
        playback = directory / "playback.json"
        if args.script:
            if args.script.resolve() == playback.resolve():
                raise ValueError("Input and output must use different paths.")
            lesson = LessonScript.model_validate_json(args.script.read_bytes())
        else:
            manifest = load_published_course(args.course)
            entry = next((item for item in manifest.lessons if item.id == args.lesson), None)
            if entry is None:
                raise ValueError(f"Unknown lesson: {args.lesson}")
            lesson = load_lesson(args.course, manifest, entry)
        directory.mkdir(parents=True, exist_ok=True)
        total = len(lesson.scenes)
        _progress(f"Generating lesson narration\n\nLesson             {lesson.title}\n"
                  f"Provider           Fish Audio\nModel              {fish.model}\n"
                  f"Preset             {lesson.preset}\nScenes             {total}\n")
        generated: set[int] = set()

        def generating(index: int) -> None:
            generated.add(index)
            _progress(f"[{index}/{total}] Scene {index}   Requesting Fish Audio...")

        def completed(index: int, duration: float) -> None:
            source = "Generated" if index in generated else "Cached"
            _progress(f"[{index}/{total}] Scene {index}   {source:<10} {duration:6.2f} s")

        result = _write_json_atomic(playback, lambda: narrate_lesson(
            fish, lesson, directory, on_generate=generating, on_clip=completed,
        ))
        _progress(f"\nNarration complete\nTotal duration     {_clock(result.cues[-1].end)}\n"
                  f"Generated          {len(generated)}\nCached             {total - len(generated)}\n"
                  f"Audio directory    {directory}\nTimeline           {playback}")
        target = Path("build") / f"{args.lesson or args.script.stem}.mp4"
        source = ("--playback", playback) if args.output else ()
        _next("render", *source, "--out", target)
        _result(playback)
        return 0
    except (ValueError, OSError) as exc:
        print(f"narrate: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codebase-lessons")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("presets", help="List lesson generation presets")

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
    add_preset(write_script)
    write_script.add_argument("--output", type=Path, default=Path("lesson-script.json"))

    create = commands.add_parser("create-course", help="Configure a new course interactively and build its lessons")
    add_wizard_args(create, "--config")
    build = commands.add_parser("build-course", help="Build and publish a course from a saved JSON config")
    build.add_argument("config", type=Path)
    add_preset(build)
    for course_parser in (create, build):
        course_parser.add_argument("--output", type=Path, default=Path("build/course"),
                                   help="Publish course to this directory (default: build/course)")
        _add_provider_args(course_parser)
        course_parser.add_argument("--fresh", action="store_true", help="Regenerate all analyses and scripts")

    serve = commands.add_parser("serve-course", help="Serve a published course and reader progress")
    serve.add_argument("course_dir", type=Path)
    serve.add_argument("--port", type=int, default=8000)

    narrate = commands.add_parser("narrate", help="Synthesize speech via the Fish Audio API")
    source = narrate.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Speak a single passage")
    source.add_argument("--file", type=Path, help="Speak a UTF-8 text file")
    source.add_argument("--script", type=Path, help="Narrate a lesson-script.json")
    source.add_argument("--lesson", help="Narrate a published lesson by ID")
    narrate.add_argument("--course", type=Path, default=Path("build/course"),
                         help="Published course directory for --lesson")
    narrate.add_argument("--output", "--out", type=Path,
                         help="WAV file for text or file input, directory for a lesson")

    render = commands.add_parser("render", help="Export a narrated lesson to MP4 with Remotion")
    render.add_argument("--playback", type=Path, default=Path("web/public/narration/playback.json"),
                        help="Playback manifest from narrate, alongside its WAV files")
    render.add_argument("--output", "--out", type=Path, default=Path("build/lesson.mp4"))
    render.add_argument("--browser-executable", type=Path, help="Use an installed Chromium executable")

    args = parser.parse_args(argv)
    if args.command == "presets":
        list_presets()
        return 0
    if args.command == "render":
        from .lesson_video import render_video

        try:
            _progress(f"Exporting MP4\nChecking timeline  {args.playback}")
            rendered = render_video(args.playback, args.output, args.browser_executable)
        except (ValueError, OSError) as exc:
            print(f"render: {exc}", file=sys.stderr)
            return 1
        _progress(f"Export complete\nTotal duration     {_clock(rendered.cues[-1].end)}\n"
                  f"Video              {args.output}")
        _result(args.output)
        return 0
    if args.command == "narrate":
        return _narrate(narrate, args)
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
    if args.command in ("create-course", "build-course"):
        if args.command == "create-course":
            if args.config.resolve() in (args.output.resolve(), (args.output / "current.json").resolve()):
                create.error("Choose a config path separate from the course directory and current.json.")
            if not run_wizard(args, args.command):
                return 1
            _progress(f"Config saved       {args.config}")
        client.max_attempts = 3
        try:
            manifest = build_course(args.config, args.output, client, preset=args.preset,
                                    fresh=args.fresh, progress=_progress)
        except (ValueError, OSError) as exc:
            print(f"{args.command}: {exc}", file=sys.stderr)
            if args.command == "create-course":
                _next("build-course", args.config, "--output", args.output)
            return 1
        _progress(f"\nCourse published\nLessons            {len(manifest.lessons)}\n"
                  f"Build directory    {args.output / 'builds' / manifest.build}\n"
                  f"Current manifest   {args.output / 'current.json'}")
        course = ("--course", args.output) if args.output != Path("build/course") else ()
        _next("narrate", "--lesson", manifest.lessons[0].id, *course)
        _result(f"Published {len(manifest.lessons)} lessons to {args.output} ({manifest.build})")
        return 0

    try:
        if args.command == "analyze-code":
            _progress(f"Analyzing code\nRevision           {args.revision[:12]}\n"
                      f"Source files       {len(args.files)}\nModel              {client.model}")
            analysis = _write_json_atomic(args.output, lambda: analyze_code(
                args.repo, args.revision, args.question, args.files, client,
            ))
            _progress(f"Analysis complete\nClaims             {len(analysis.claims)}\n"
                      f"Open questions     {len(analysis.open_questions)}\nAnalysis           {args.output}")
            if analysis.claims:
                _next("write-lesson-script", "--analysis", args.output)
        else:
            if args.output.exists() and args.analysis.samefile(args.output):
                raise ValueError("--output must be a different file from --analysis.")
            analysis = CodeAnalysis.model_validate_json(args.analysis.read_text(encoding="utf-8"))
            preset = args.preset or DEFAULT_PRESET
            _progress(f"Writing lesson script\nAnalysis           {args.analysis}\n"
                      f"Preset             {preset}\nModel              {client.model}")
            script = _write_json_atomic(args.output, lambda: write_lesson_script(
                analysis, client, args.objective, preset, progress=_progress,
            ))
            _progress(f"Script complete\nLesson             {script.title}\n"
                      f"Scenes             {len(script.scenes)}\nScript             {args.output}")
            _next("narrate", "--script", args.output)
    except (ValueError, OSError) as exc:
        print(f"{args.command}: {exc}", file=sys.stderr)
        return 1
    _result(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
