from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Citation(Record):
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)

    @model_validator(mode="after")
    def require_ordered_range(self) -> Self:
        if self.end_line < self.start_line:
            raise ValueError("Citation end_line must be at least start_line.")
        return self


class DraftClaim(Record):
    text: Text
    citations: list[Citation] = Field(min_length=1)


class AnalysisDraft(Record):
    claims: list[DraftClaim]
    open_questions: list[Text]

    @model_validator(mode="after")
    def require_answer_or_question(self) -> Self:
        if not self.claims and not self.open_questions:
            raise ValueError("Provide cited claims or an open question.")
        return self


class Excerpt(Citation):
    excerpt: str

    @model_validator(mode="after")
    def require_matching_line_count(self) -> Self:
        span = self.end_line - self.start_line + 1
        # An empty excerpt represents one blank line.
        if self.excerpt.count("\n") + 1 != span:
            raise ValueError("Excerpt line count must match the citation range.")
        return self


class Claim(Record):
    id: Text
    text: Text
    citations: list[Excerpt] = Field(min_length=1)


class CodeAnalysis(Record):
    revision: str
    files: list[str]
    question: str
    model: str
    claims: list[Claim]
    open_questions: list[Text]

    @model_validator(mode="after")
    def validate_answer(self) -> Self:
        if not self.claims and not self.open_questions:
            raise ValueError("Provide cited claims or an open question.")
        if len({claim.id for claim in self.claims}) != len(self.claims):
            raise ValueError("Claim IDs must be unique.")

        selected_files = set(self.files)
        for claim in self.claims:
            for citation in claim.citations:
                if citation.path not in selected_files:
                    raise ValueError(
                        f"Citation path {citation.path!r} is not in selected files."
                    )
        return self
