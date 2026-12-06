from typing import Literal, Self

from pydantic import Field, model_validator

from ..code_analysis.models import Claim, Record, Text

VisualType = Literal["code_trace", "step_table", "formula"]


def _require_unique_values(values: list[str], label: str, *, case_insensitive: bool = False) -> None:
    seen: set[str] = set()
    for value in values:
        key = value.casefold() if case_insensitive else value
        if key in seen:
            raise ValueError(f"Duplicate {label}: {value!r}")
        seen.add(key)


class DraftScene(Record):
    cue: Text
    narration: Text
    visual_type: VisualType
    visible_values: list[Text] = Field(min_length=1)
    claim_ids: list[Text] = Field(min_length=1)


class WorkedExample(Record):
    prompt: Text
    steps: list[Text] = Field(min_length=1)
    outcome: Text
    claim_ids: list[Text] = Field(min_length=1)


class DraftClarificationTopic(Record):
    label: Text
    prompt: Text
    claim_ids: list[Text] = Field(min_length=1)


class LessonScriptDraft(Record):
    """Model response shape. LessonScript checks cue and topic-label uniqueness."""

    title: Text
    scenes: list[DraftScene] = Field(min_length=1)
    worked_example: WorkedExample
    clarification_topics: list[DraftClarificationTopic] = Field(min_length=2, max_length=3)


class Scene(DraftScene):
    id: Text


class ClarificationTopic(DraftClarificationTopic):
    id: Text


class LessonScript(Record):
    revision: str
    files: list[str]
    source_question: Text
    objective: Text
    model: str
    title: Text
    scenes: list[Scene] = Field(min_length=1)
    worked_example: WorkedExample
    clarification_topics: list[ClarificationTopic] = Field(min_length=2, max_length=3)
    claims: list[Claim]

    @model_validator(mode="after")
    def validate_script(self) -> Self:
        _require_unique_values([claim.id for claim in self.claims], "claim ID")
        _require_unique_values([scene.id for scene in self.scenes], "scene ID")
        _require_unique_values([scene.cue for scene in self.scenes], "scene cue", case_insensitive=True)
        _require_unique_values([topic.id for topic in self.clarification_topics], "topic ID")
        _require_unique_values(
            [topic.label for topic in self.clarification_topics],
            "clarification topic label",
            case_insensitive=True,
        )

        selected_files = set(self.files)
        for claim in self.claims:
            for citation in claim.citations:
                if citation.path not in selected_files:
                    raise ValueError(
                        f"Citation path {citation.path!r} is not in selected files."
                    )

        known_claim_ids = {claim.id for claim in self.claims}

        def check_refs(claim_ids: list[str], owner: str) -> None:
            _require_unique_values(claim_ids, f"claim ID in {owner}")
            for claim_id in claim_ids:
                if claim_id not in known_claim_ids:
                    raise ValueError(f"Unknown claim ID in {owner}: {claim_id!r}")

        for scene in self.scenes:
            check_refs(scene.claim_ids, f"scene {scene.id}")
        check_refs(self.worked_example.claim_ids, "worked_example")
        for topic in self.clarification_topics:
            check_refs(topic.claim_ids, f"clarification topic {topic.id}")

        return self
