import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from codebase_lessons.cli import main
from codebase_lessons.code_analysis.models import CodeAnalysis
from codebase_lessons.lesson_scripts import LessonScript, LessonScriptDraft, write_lesson_script
from codebase_lessons.lesson_scripts.prompt import build_messages


@pytest.fixture
def sample_analysis() -> CodeAnalysis:
    return CodeAnalysis.model_validate(
        {
            "revision": "a" * 40,
            "files": ["paint.py"],
            "question": "How does pick_swatch choose a color?",
            "model": "analyzer-model",
            "claims": [
                {
                    "id": "C1",
                    "text": "pick_swatch checks candidates in the supplied order.",
                    "citations": [
                        {
                            "path": "paint.py",
                            "start_line": 1,
                            "end_line": 2,
                            "excerpt": "for swatch in swatches:\n    if swatch.ok:",
                        }
                    ],
                },
                {
                    "id": "C2",
                    "text": "pick_swatch stops at the first failing swatch and returns the last passing one.",
                    "citations": [
                        {
                            "path": "paint.py",
                            "start_line": 3,
                            "end_line": 5,
                            "excerpt": "        best = swatch\n    else:\n        break",
                        }
                    ],
                },
                {
                    "id": "C3",
                    "text": "pick_swatch returns None when no swatch passed before stopping.",
                    "citations": [
                        {
                            "path": "paint.py",
                            "start_line": 6,
                            "end_line": 6,
                            "excerpt": "return best",
                        }
                    ],
                },
            ],
            "open_questions": ["Where does the input list come from?"],
        }
    )


def valid_draft() -> dict:
    return {
        "title": "How pick_swatch stops on first failure",
        "scenes": [
            {
                "cue": "walk-in-order",
                "narration": "pick_swatch scans candidates in the order they arrive.",
                "visual_type": "code_trace",
                "visible_values": ["for swatch in swatches"],
                "claim_ids": ["C1", "C1"],
            },
            {
                "cue": "stop-on-fail",
                "narration": "Each passing swatch updates best, and the first failure breaks the loop.",
                "visual_type": "step_table",
                "visible_values": ["blue -> pass (best=blue)", "red -> fail (break)"],
                "claim_ids": ["C2"],
            },
        ],
        "worked_example": {
            "prompt": "Swatches [blue(ok), green(ok), red(fail), gold(ok)]",
            "steps": [
                "blue passes -> best = blue",
                "green passes -> best = green",
                "red fails -> loop breaks before checking gold",
            ],
            "outcome": "green",
            "claim_ids": ["C1", "C2"],
        },
        "clarification_topics": [
            {
                "label": "First failure",
                "prompt": "Trace why gold is skipped after red fails.",
                "claim_ids": ["C2"],
            },
            {
                "label": "Order rule",
                "prompt": "Explain why input order matters.",
                "claim_ids": ["C1"],
            },
        ],
    }


class FixedClient:
    model = "writer-model"

    def __init__(self, payload: dict):
        self.payload = payload
        self.calls = 0

    def complete(self, messages, name, schema):
        self.calls += 1
        return json.dumps(self.payload)


def test_write_lesson_script_builds_self_contained_script(sample_analysis):
    draft = valid_draft()
    draft["worked_example"]["claim_ids"] = ["C2", "C1", "C2"]
    client = FixedClient(draft)
    script = write_lesson_script(sample_analysis, client)

    assert script.format_version == 2
    assert script.revision == sample_analysis.revision
    assert script.files == ["paint.py"]
    assert script.source_question == sample_analysis.question
    assert script.objective == sample_analysis.question
    assert script.model == "writer-model"
    assert [scene.id for scene in script.scenes] == ["S1", "S2"]
    assert script.scenes[0].claim_ids == ["C1"]
    assert script.worked_example.claim_ids == ["C2", "C1"]
    assert [topic.id for topic in script.clarification_topics] == ["T1", "T2"]
    assert [claim.id for claim in script.claims] == ["C1", "C2"]

    reloaded = LessonScript.model_validate_json(script.model_dump_json())
    assert reloaded == script


def test_script_preserves_delivery_and_literal_code(sample_analysis):
    draft = valid_draft()
    line = "[curious] What about swatches[0]?[break] Check the <slow>first</slow> item."
    draft["scenes"][0].update(narration=line, visible_values=["swatches[0]"])
    script = write_lesson_script(sample_analysis, FixedClient(draft))
    saved = LessonScript.model_validate_json(script.model_dump_json())
    scene = saved.scenes[0]
    assert scene.narration == line
    assert scene.transcript == "What about swatches[0]? Check the first item."
    assert scene.visible_values == ["swatches[0]"]
    assert saved.claims[0] == sample_analysis.claims[0]
    assert saved.scenes[1].transcript == draft["scenes"][1]["narration"]


@pytest.mark.parametrize("line", [
    "[calm] [break]", "<slow>first", "<emphasis>blue</slow>", "</soft>color",
    "<slow>the <stress>first</stress> swatch</slow>",
])
def test_bad_delivery_fails_before_publication(sample_analysis, line):
    draft = valid_draft()
    draft["scenes"][0]["narration"] = line
    with pytest.raises(ValueError, match="narration control|spoken words"):
        write_lesson_script(sample_analysis, FixedClient(draft))


def test_write_lesson_script_uses_custom_objective(sample_analysis):
    script = write_lesson_script(
        sample_analysis,
        FixedClient(valid_draft()),
        objective="  Explain early termination in pick_swatch  ",
    )
    assert script.objective == "Explain early termination in pick_swatch"


def test_unknown_references_report_the_scene_even_without_any_matching_claims(sample_analysis):
    draft = valid_draft()
    for section in (*draft["scenes"], draft["worked_example"], *draft["clarification_topics"]):
        section["claim_ids"] = ["C99"]
    with pytest.raises(ValueError, match="Unknown claim ID in scene S1: 'C99'"):
        write_lesson_script(sample_analysis, FixedClient(draft))


def test_write_lesson_script_rejects_claimless_analysis_before_calling_model():
    analysis = CodeAnalysis.model_validate(
        {
            "revision": "a" * 40,
            "files": ["paint.py"],
            "question": "Who wrote this?",
            "model": "analyzer-model",
            "claims": [],
            "open_questions": ["Who authored paint.py?"],
        }
    )
    client = FixedClient(valid_draft())

    with pytest.raises(ValueError, match="without cited claims"):
        write_lesson_script(analysis, client)
    assert client.calls == 0


def test_write_lesson_script_rejects_blank_objective_before_calling_model(sample_analysis):
    client = FixedClient(valid_draft())

    with pytest.raises(ValueError, match="non-empty learning objective"):
        write_lesson_script(sample_analysis, client, objective="   ")
    assert client.calls == 0


def _mutate_draft(mutator) -> dict:
    draft = valid_draft()
    mutator(draft)
    return draft


@pytest.mark.parametrize(
    ("mutator", "match"),
    [
        (lambda d: d["scenes"][0].update(claim_ids=["C99"]), "Unknown claim ID"),
        (lambda d: d["worked_example"].update(claim_ids=["C99"]), "Unknown claim ID"),
        (lambda d: d["clarification_topics"][0].update(claim_ids=["C99"]), "Unknown claim ID"),
        (lambda d: d["scenes"][1].update(cue="WALK-IN-ORDER"), "Duplicate scene cue"),
        (lambda d: d["clarification_topics"][1].update(label="first failure"), "Duplicate clarification topic label"),
        (lambda d: d["scenes"][0].update(visual_type="video"), "code_trace"),
        (lambda d: d.update(clarification_topics=d["clarification_topics"][:1]), "at least 2 items"),
        (
            lambda d: d["clarification_topics"].extend(
                [
                    {"label": "Third", "prompt": "Third.", "claim_ids": ["C1"]},
                    {"label": "Fourth", "prompt": "Fourth.", "claim_ids": ["C2"]},
                ]
            ),
            "at most 3 items",
        ),
        (lambda d: d["scenes"].clear(), "at least 1 item"),
        (lambda d: d.update(extra_field=True), "Extra inputs are not permitted"),
    ],
)
def test_write_lesson_script_rejects_invalid_drafts(sample_analysis, mutator, match):
    draft = _mutate_draft(mutator)
    client = FixedClient(draft)
    with pytest.raises(ValueError, match=match):
        write_lesson_script(sample_analysis, client)
    assert client.calls == 1


@pytest.mark.parametrize(("values", "message"), [
    ([["still", "too", "many"]], "hook expects 1 to 2"),
    ([], "Expected visual corrections for 1 scene"),
])
def test_visual_correction_is_bounded_and_revalidated(sample_analysis, values, message):
    draft = valid_draft()
    draft["scenes"][0].update(visual_type="hook", visible_values=["one", "two", "three"])
    client = Mock(model="writer-model")
    client.complete.side_effect = [json.dumps(draft), json.dumps({"visible_values": values})]
    with pytest.raises(ValueError, match=message):
        write_lesson_script(sample_analysis, client)
    assert client.complete.call_count == 2


def test_bad_layouts_share_one_request_and_keep_scene_order(sample_analysis):
    draft = valid_draft()
    draft["scenes"][0].update(visual_type="hook", visible_values=["one", "two", "three"])
    draft["scenes"][1].update(visual_type="comparison", visible_values=["blue"])
    values = [["Which swatch?"], ["Blue passes", "Red fails"]]
    client = Mock(model="writer-model")
    client.complete.side_effect = [json.dumps(draft), json.dumps({"visible_values": values})]
    script = write_lesson_script(sample_analysis, client)
    assert [scene.visible_values for scene in script.scenes] == values
    assert client.complete.call_count == 2


def test_saved_lesson_script_reload_validation(sample_analysis):
    saved = write_lesson_script(sample_analysis, FixedClient(valid_draft())).model_dump(mode="json")

    bad_unknown = deepcopy(saved)
    bad_unknown["scenes"][0]["claim_ids"] = ["C99"]
    with pytest.raises(ValidationError, match="Unknown claim ID"):
        LessonScript.model_validate_json(json.dumps(bad_unknown))

    bad_dup_scene_id = deepcopy(saved)
    bad_dup_scene_id["scenes"][1]["id"] = "S1"
    with pytest.raises(ValidationError, match="Duplicate scene ID"):
        LessonScript.model_validate_json(json.dumps(bad_dup_scene_id))

    bad_dup_ref = deepcopy(saved)
    bad_dup_ref["worked_example"]["claim_ids"] = ["C1", "C1"]
    with pytest.raises(ValidationError, match="Duplicate claim ID"):
        LessonScript.model_validate_json(json.dumps(bad_dup_ref))

    bad_file = deepcopy(saved)
    bad_file["claims"][0]["citations"][0]["path"] = "other.py"
    with pytest.raises(ValidationError, match="not in selected files"):
        LessonScript.model_validate_json(json.dumps(bad_file))


def test_prompt_keeps_claims_and_open_questions_in_user_data(sample_analysis):
    system, user = build_messages(sample_analysis, "Teach pick_swatch")
    assert system["role"] == "system"
    assert user["role"] == "user"
    guide = (Path(__file__).parents[1] / "src/codebase_lessons/lesson_scripts"
             / "fish-audio-scriptwriter/references/narration.md").read_text(encoding="utf-8")
    assert guide.strip() and guide in system["content"]
    payload = json.loads(user["content"])
    assert payload["objective"] == "Teach pick_swatch"
    assert payload["source_question"] == sample_analysis.question
    assert payload["claims"] == [claim.model_dump(mode="json") for claim in sample_analysis.claims]
    assert payload["open_questions"] == sample_analysis.open_questions


@pytest.mark.parametrize("kind", [
    "hook", "context", "counter", "prediction", "data_flow", "architecture", "comparison", "recap",
])
def test_story_visuals_are_prompted_and_validated(sample_analysis, kind):
    system, _ = build_messages(sample_analysis, "Explain the choice")
    assert f'"{kind}"' in system["content"]
    draft = valid_draft()
    scene = draft["scenes"][0]
    scene.update(visual_type=kind, visible_values=["Blue", "Green"])
    assert write_lesson_script(sample_analysis, FixedClient(draft)).scenes[0].visual_type == kind
    scene["visible_values"] *= 3
    with pytest.raises(ValidationError, match=kind):
        LessonScriptDraft.model_validate(draft)


def test_system_prompt_example_fits_draft_schema(sample_analysis):
    system, _ = build_messages(sample_analysis, "Teach pick_swatch")
    content = system["content"]
    example, _ = json.JSONDecoder().raw_decode(content[content.index("{"):])
    LessonScriptDraft.model_validate(example)


def test_cli_rejects_output_pointing_to_analysis(sample_analysis, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    analysis_path = tmp_path / "input.json"
    original = sample_analysis.model_dump_json().encode()
    analysis_path.write_bytes(original)
    monkeypatch.setattr("codebase_lessons.cli.write_lesson_script", lambda *a, **kw: pytest.fail("Called writer"))
    assert main([
        "write-lesson-script", "--analysis", "input.json", "--output", str(analysis_path),
        "--base-url", "http://localhost/v1", "--model", "test",
    ]) == 1
    assert "--output must be a different file from --analysis" in capsys.readouterr().err
    assert analysis_path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [analysis_path]


@pytest.mark.parametrize("destination", ["existing-directory", "missing/script.json"])
def test_cli_write_script_invalid_destination_fails_before_generation(
    sample_analysis, tmp_path, monkeypatch, destination
):
    analysis_path = tmp_path / "code-analysis.json"
    analysis_path.write_text(sample_analysis.model_dump_json(), encoding="utf-8")
    (tmp_path / "existing-directory").mkdir()

    def unexpected_call(*args, **kwargs):
        pytest.fail("Started script generation before checking output destination")

    monkeypatch.setattr("codebase_lessons.cli.write_lesson_script", unexpected_call)
    args = [
        "write-lesson-script",
        "--analysis",
        str(analysis_path),
        "--base-url",
        "http://localhost/v1",
        "--model",
        "test",
        "--output",
        str(tmp_path / destination),
    ]
    assert main(args) == 1


def test_cli_write_script_rejects_bad_analysis_without_touching_output(
    tmp_path, monkeypatch
):
    bad_analysis = tmp_path / "bad.json"
    bad_analysis.write_text('{"not": "valid"}', encoding="utf-8")
    output = tmp_path / "lesson-script.json"
    output.write_text("existing-script", encoding="utf-8")

    def unexpected_call(*args, **kwargs):
        pytest.fail("Called writer on invalid analysis")

    monkeypatch.setattr("codebase_lessons.cli.write_lesson_script", unexpected_call)
    args = [
        "write-lesson-script",
        "--analysis",
        str(bad_analysis),
        "--base-url",
        "http://localhost/v1",
        "--model",
        "test",
        "--output",
        str(output),
    ]
    assert main(args) == 1
    assert output.read_text(encoding="utf-8") == "existing-script"


def test_cli_write_lesson_script_through_compatible_server(
    sample_analysis, tmp_path, monkeypatch, model_server, capsys
):
    analysis_path = tmp_path / "code-analysis.json"
    analysis_path.write_text(sample_analysis.model_dump_json(), encoding="utf-8")
    output = tmp_path / "lesson-script.json"
    replies, requests = model_server
    bad_draft = _mutate_draft(lambda d: d["scenes"][0].update(claim_ids=["C99"]))
    replies.extend([valid_draft(), bad_draft])

    monkeypatch.setenv("OPENAI_MODEL", "writer-model")
    monkeypatch.setenv("OPENAI_API_KEY", "writer-key")
    args = [
        "write-lesson-script",
        "--analysis",
        str(analysis_path),
        "--objective",
        "Teach early break",
        "--preset", "deep-dive",
        "--output",
        str(output),
    ]
    assert main(args) == 0
    report = capsys.readouterr()
    assert report.out.strip() == str(output)
    assert "Script complete" in report.err and "narrate --script" in report.err
    assert "writer-key" not in report.err
    saved = output.read_bytes()
    before_failure = set(output.parent.iterdir())
    assert main([*args, "--response-format", "json_object"]) == 1
    assert output.read_bytes() == saved
    assert set(output.parent.iterdir()) == before_failure

    path, auth, body = requests[0]
    assert (path, auth, body["model"]) == ("/v1/chat/completions", "Bearer writer-key", "writer-model")
    wire = body["response_format"]["json_schema"]
    assert wire["name"] == "lesson_script"
    assert wire["strict"]
    assert "minItems" not in wire["schema"]["properties"]["clarification_topics"]
    assert "maxItems" not in wire["schema"]["properties"]["clarification_topics"]
    assert requests[1][2]["response_format"] == {"type": "json_object"}

    reloaded = LessonScript.model_validate_json(saved.decode("utf-8"))
    assert reloaded.objective == "Teach early break"
    assert reloaded.preset == "deep-dive"
    assert "180-300 seconds" in body["messages"][0]["content"]
    assert [scene.id for scene in reloaded.scenes] == ["S1", "S2"]
    assert [claim.id for claim in reloaded.claims] == ["C1", "C2"]
