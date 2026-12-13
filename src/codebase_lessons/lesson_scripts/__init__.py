"""Turn a validated CodeAnalysis into a source-grounded lesson script."""

import json
from collections.abc import Callable

from pydantic import ValidationError

from ..code_analysis.models import CodeAnalysis
from ..generation import DEFAULT_PRESET, Preset
from ..model_client import ChatClient
from .models import (
    ClarificationTopic,
    LessonScript,
    LessonScriptDraft,
    Scene,
    VisualCorrections,
    VisualType,
    VisualValueCountError,
    WorkedExample,
)
from .prompt import build_messages, correction_messages

__all__ = [
    "ClarificationTopic",
    "LessonScript",
    "LessonScriptDraft",
    "Scene",
    "VisualType",
    "WorkedExample",
    "write_lesson_script",
]


def _validate_draft(response: str, client: ChatClient, progress: Callable[[str], None]) -> LessonScriptDraft:
    try:
        return LessonScriptDraft.model_validate_json(response)
    except ValidationError as exc:
        errors = exc.errors(include_input=False)
        if not all(isinstance(e.get("ctx", {}).get("error"), VisualValueCountError) for e in errors):
            raise

    # Only the rejected labels can be replaced. Keep the original narration and evidence.
    draft = json.loads(response)
    scenes = [draft["scenes"][error["loc"][1]] for error in errors]
    targets = [
        {"constraint": str(error["ctx"]["error"]), "narration": scene["narration"],
         "visible_values": scene["visible_values"]}
        for scene, error in zip(scenes, errors, strict=True)
    ]
    progress("  Script     Correcting visual labels (one attempt)...")
    reply = client.complete(correction_messages(targets), "visual_corrections", VisualCorrections.model_json_schema())
    corrections = VisualCorrections.model_validate_json(reply)
    if len(corrections.visible_values) != len(scenes):
        raise ValueError(f"Expected visual corrections for {len(scenes)} scene(s).")
    for scene, values in zip(scenes, corrections.visible_values, strict=True):
        scene["visible_values"] = values
    return LessonScriptDraft.model_validate(draft)


def write_lesson_script(
    analysis: CodeAnalysis,
    client: ChatClient,
    objective: str | None = None,
    preset: Preset = DEFAULT_PRESET,
    *,
    progress: Callable[[str], None] = lambda _: None,
) -> LessonScript:
    target_objective = (analysis.question if objective is None else objective).strip()
    if not target_objective:
        raise ValueError("Supply a non-empty learning objective.")
    if not analysis.claims:
        raise ValueError("Cannot write a lesson script without cited claims.")

    response = client.complete(
        build_messages(analysis, target_objective, preset),
        "lesson_script",
        LessonScriptDraft.model_json_schema(),
    )
    draft = _validate_draft(response, client, progress)

    content = draft.model_dump()
    for index, scene in enumerate(content["scenes"], start=1):
        scene["id"] = f"S{index}"
    for index, topic in enumerate(content["clarification_topics"], start=1):
        topic["id"] = f"T{index}"

    referenced_ids: set[str] = set()
    for section in (*content["scenes"], content["worked_example"], *content["clarification_topics"]):
        section["claim_ids"] = list(dict.fromkeys(section["claim_ids"]))
        referenced_ids.update(section["claim_ids"])

    return LessonScript(
        format_version=2, preset=preset,
        revision=analysis.revision,
        files=analysis.files,
        source_question=analysis.question,
        objective=target_objective,
        model=client.model,
        claims=[claim for claim in analysis.claims if claim.id in referenced_ids],
        **content,
    )
