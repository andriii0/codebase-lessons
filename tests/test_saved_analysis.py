import json

import pytest
from pydantic import ValidationError

from codebase_lessons.code_analysis.models import AnalysisDraft, CodeAnalysis


@pytest.fixture
def saved_answer():
    return {
        "revision": "a" * 40,
        "files": ["notes.txt"],
        "question": "Where are the notes kept?",
        "model": "test-model",
        "claims": [
            {
                "id": "claim-1",
                "text": "The notes are in notes.txt.",
                "citations": [
                    {
                        "path": "notes.txt",
                        "start_line": 2,
                        "end_line": 3,
                        "excerpt": "blue\ngreen",
                    }
                ],
            }
        ],
        "open_questions": [],
    }


@pytest.mark.parametrize(
    ("excerpt", "end_line"),
    [("blue\ngreen", 3), ("", 2), ("blue\n", 3), ("blue\u2028green", 2)],
)
def test_saved_analysis_accepts_matching_lf_line_counts(saved_answer, excerpt, end_line):
    saved_answer["claims"][0]["citations"][0].update(excerpt=excerpt, end_line=end_line)

    analysis = CodeAnalysis.model_validate_json(json.dumps(saved_answer))

    assert analysis.model_dump(mode="json") == saved_answer


@pytest.mark.parametrize("excerpt", ["", "blue", "blue\ngreen\n"])
def test_saved_analysis_rejects_mismatched_excerpt_line_count(saved_answer, excerpt):
    saved_answer["claims"][0]["citations"][0]["excerpt"] = excerpt

    with pytest.raises(ValidationError, match="Excerpt line count"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


@pytest.mark.parametrize(
    ("start_line", "end_line", "message"),
    [
        (0, 1, "greater than or equal to 1"),
        (1, 0, "greater than or equal to 1"),
        (3, 2, "end_line must be at least start_line"),
    ],
)
def test_saved_and_draft_citations_require_positive_ordered_ranges(
    saved_answer, start_line, end_line, message
):
    claim = saved_answer["claims"][0]
    citation = {"path": "notes.txt", "start_line": start_line, "end_line": end_line}
    claim["citations"][0].update(citation)
    draft = {
        "claims": [{"text": claim["text"], "citations": [citation]}],
        "open_questions": [],
    }

    with pytest.raises(ValidationError, match=message):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))
    with pytest.raises(ValidationError, match=message):
        AnalysisDraft.model_validate_json(json.dumps(draft))


def test_saved_claim_requires_an_excerpt(saved_answer):
    saved_answer["claims"][0]["citations"] = []

    with pytest.raises(ValidationError, match="at least 1 item"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


@pytest.mark.parametrize("claim_id", ["", " \t "])
def test_saved_claim_requires_a_nonblank_id(saved_answer, claim_id):
    saved_answer["claims"][0]["id"] = claim_id

    with pytest.raises(ValidationError):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


def test_saved_analysis_requires_unique_claim_ids(saved_answer):
    claim = saved_answer["claims"][0]
    saved_answer["claims"].append({**claim, "text": "The note lists two colors."})

    with pytest.raises(ValidationError, match="Claim IDs must be unique"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


def test_saved_analysis_requires_all_excerpt_paths_to_be_selected(saved_answer):
    citations = saved_answer["claims"][0]["citations"]
    citations.append({**citations[0], "path": "other-notes.txt"})

    with pytest.raises(ValidationError, match="not in selected files"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


def test_saved_analysis_rejects_blank_open_questions(saved_answer):
    saved_answer["open_questions"] = [" \t "]

    with pytest.raises(ValidationError, match="at least 1 character"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))


def test_saved_analysis_accepts_question_only_answers(saved_answer):
    saved_answer["claims"] = []
    saved_answer["open_questions"] = ["  Are there more notes?  "]

    analysis = CodeAnalysis.model_validate_json(json.dumps(saved_answer))

    assert analysis.claims == []
    assert analysis.open_questions == ["Are there more notes?"]


def test_saved_analysis_requires_claims_or_an_open_question(saved_answer):
    saved_answer["claims"] = []

    with pytest.raises(ValidationError, match="Provide cited claims or an open question"):
        CodeAnalysis.model_validate_json(json.dumps(saved_answer))
