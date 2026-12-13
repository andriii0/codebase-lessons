"""Reuse only validated artifacts from the same lesson in the current build."""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from ..code_analysis import analyze_snapshot
from ..code_analysis.models import AnalysisDraft, CodeAnalysis
from ..code_analysis.prompt import build_messages as analysis_messages
from ..generation import Preset
from ..lesson_scripts import LessonScript, LessonScriptDraft, write_lesson_script
from ..lesson_scripts.prompt import build_messages as script_messages
from ..model_client import ChatClient


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _key(client: ChatClient, revision: str, messages: list[dict], schema: dict) -> str:
    request = [client.model, getattr(client, "base_url", None), getattr(client, "response_format", None),
               revision.lower(), messages, schema]
    return _digest(json.dumps(request, ensure_ascii=False).encode())


def _load(previous: Path | None, filename: str, key: str, model):
    if previous is None:
        return None
    try:
        index = json.loads((previous / "generation.json").read_bytes())
        payload = (previous / filename).read_bytes()
        if index[filename] == [key, _digest(payload)]:
            return model.model_validate_json(payload)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


def build_lesson(
    directory: Path, previous: Path | None, client: ChatClient, sources: dict[str, list[str]],
    revision: str, question: str, objective: str | None, preset: Preset,
    progress: Callable[[str], None],
) -> LessonScript:
    analysis_key = _key(client, revision, analysis_messages(question, sources), AnalysisDraft.model_json_schema())
    analysis = _load(previous, "code-analysis.json", analysis_key, CodeAnalysis)
    if analysis is None:
        progress("  Analysis   Generating...")
        analysis = analyze_snapshot(sources, revision, question, client)
    else:
        progress("  Analysis   Cached")

    target = question if objective is None else objective.strip()
    script_key = _key(client, analysis_key, script_messages(analysis, target, preset),
                      LessonScriptDraft.model_json_schema())
    script = _load(previous, "lesson-script.json", script_key, LessonScript)
    if script is None:
        progress("  Script     Generating...")
        script = write_lesson_script(analysis, client, objective, preset, progress=progress)
    else:
        progress("  Script     Cached")

    index = {}
    for filename, key, artifact in (
        ("code-analysis.json", analysis_key, analysis),
        ("lesson-script.json", script_key, script),
    ):
        path = directory / filename
        path.write_text(artifact.model_dump_json(indent=2), encoding="utf-8")
        payload = path.read_bytes()
        type(artifact).model_validate_json(payload)
        index[filename] = [key, _digest(payload)]
    (directory / "generation.json").write_text(json.dumps(index), encoding="utf-8")
    return script
