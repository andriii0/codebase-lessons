"""Turn a validated CodeAnalysis into a source-grounded lesson script."""

from ..code_analysis.models import CodeAnalysis
from ..generation import DEFAULT_PRESET, Preset
from ..model_client import ChatClient
from .models import (
    ClarificationTopic,
    LessonScript,
    LessonScriptDraft,
    Scene,
    VisualType,
    WorkedExample,
)
from .prompt import build_messages

__all__ = [
    "ClarificationTopic",
    "LessonScript",
    "LessonScriptDraft",
    "Scene",
    "VisualType",
    "WorkedExample",
    "write_lesson_script",
]


def write_lesson_script(
    analysis: CodeAnalysis,
    client: ChatClient,
    objective: str | None = None,
    preset: Preset = DEFAULT_PRESET,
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
    draft = LessonScriptDraft.model_validate_json(response)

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
