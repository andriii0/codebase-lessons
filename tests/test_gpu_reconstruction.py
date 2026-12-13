import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from evaluation import gpu_reconstruction as gpu


def test_lesson_view_excludes_hidden_material():
    scene = SimpleNamespace(cue="Title", transcript="Spoken", visible_values=["Shown"], narration="HIDDEN")
    script = SimpleNamespace(title="Example", scenes=[scene], claims=["HIDDEN"], worked_example="HIDDEN")
    assert gpu.lesson_view(script) == {
        "title": "Example", "scenes": [{"heading": "Title", "speech": "Spoken", "steps": ["Shown"]}],
    }


def prediction(case="example"):
    return {"id": case, "available": True, "has_hourly_price": True, "at_capacity": None}


def test_strict_ids_presence_and_availability():
    answers = {"example": {"available": True, "usd_per_hour": "5"}}
    p = prediction()
    assert gpu.score(gpu.Batch(predictions=[p]), answers) == {"example": []}
    for items in ([], [p, p], [prediction("other")]):
        with pytest.raises(ValueError, match="IDs"):
            gpu.score(gpu.Batch(predictions=items), answers)
    missing = {**p, "available": False, "has_hourly_price": False}
    assert gpu.score(gpu.Batch(predictions=[missing]), answers)["example"] == ["available", "has_hourly_price"]
    with pytest.raises(ValidationError):
        gpu.Prediction(**{**p, "available": 1})


def test_each_breakdown_field_counts_and_ties_round_to_even():
    fields = dict.fromkeys(gpu.PRECISION, "2")
    expected = {"available": True, "usd_per_hour": "5", "at_capacity": fields}
    p = gpu.Prediction(**prediction())
    assert gpu.errors(p, expected) == ["at_capacity"]
    p.at_capacity = gpu.Breakdown(**fields)
    assert gpu.errors(p, {"available": True, "usd_per_hour": "5"}) == ["at_capacity"]
    for field in fields:
        p.at_capacity = gpu.Breakdown(**{**fields, field: "9"})
        assert gpu.errors(p, expected) == [field]
    assert gpu.matches("2.5", "2", "1")
    assert gpu.matches("2.05", "2", "0.1")
    assert gpu.matches("2.00005", "2", "0.0001")
    for value in ("2.00006", "NaN", "Infinity", "invalid", ""):
        assert not gpu.matches(value, "2", "0.0001")


def test_partial_calculation_is_a_wrong_prediction():
    fields = dict.fromkeys(gpu.PRECISION, "2")
    fields["requests_per_hour"] = ""
    p = gpu.Prediction(**{**prediction(), "at_capacity": fields})
    expected = {"available": True, "usd_per_hour": "7"}
    assert gpu.errors(p, expected) == ["at_capacity"]
    expected["at_capacity"] = dict.fromkeys(gpu.PRECISION, "2")
    assert gpu.errors(p, expected) == ["requests_per_hour"]


def test_two_pass_isolation_resume_and_replay(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "HERE", tmp_path)
    out = tmp_path / "run"
    client = Mock(response_format="json_schema")
    calls = []

    def complete(messages, stage, schema):
        assert len(messages) == 2
        payload = json.loads(messages[1]["content"])
        assert "reference_secret" not in str(messages)
        assert payload.pop("request_id")
        calls.append((messages[1]["content"], stage))
        if stage == "rules":
            assert set(payload) == {"material"}
            assert not (out / "task-1-predictions.json").exists()
            return json.dumps({"rules": f"rule {len(calls)}"})
        assert len(list(out.glob("*-rules.json"))) == 9
        assert payload == {"rules": f"rule {len(calls)-9}", "cases": data["cases"]}
        return json.dumps({"predictions": [prediction(str(i)) for i in reversed(range(4))]})

    client.complete.side_effect = complete
    data = {"materials": {"lesson": "lesson only", "docs": "docs only", "task": ""},
            "cases": [{"id": str(i), "input": {"value": i}} for i in range(4)],
            "reviewer": "reviewer", "protocol": [gpu.TASK, gpu.LEARN, gpu.PREDICT,
                                                 gpu.Rules.model_json_schema(), gpu.Batch.model_json_schema()]}
    gpu.save(tmp_path / "case-inputs.json", {"cases": [
        {"id": c["id"], "function": "_gpu_cost_basis", "kwargs": c["input"]} for c in data["cases"]
    ]})
    gpu.save(tmp_path / "reference-answers.json", {"cases": [
        {"id": str(i), "expected": {"available": True, "usd_per_hour": "5", "source": "reference_secret"}}
        for i in range(4)
    ]})
    gpu.collect(client, data, out)
    assert [json.loads(body)["material"] for body, _ in calls[:3]] == ["lesson only", "docs only", ""]
    assert [stage for _, stage in calls] == ["rules"] * 9 + ["predictions"] * 9
    assert len({json.loads(body)["request_id"] for body, _ in calls}) == 18
    gpu.collect(client, data, out)
    assert len(calls) == 18
    report = gpu.evaluate(out)
    assert len(report["trials"]) == 9
    assert all(t["correct"] == 4 for t in report["trials"].values())
    assert gpu.evaluate(out) == report
    broken = {**data, "cases": []}
    gpu.save(out / "protocol.json", broken)
    with pytest.raises(ValueError, match="Frozen cases"):
        gpu.evaluate(out)
    gpu.save(out / "protocol.json", {**data, "response_format": client.response_format})
    frozen = out / "task-2-rules.json"
    archived = frozen.read_bytes()
    frozen.unlink()
    with pytest.raises(ValueError, match="Missing frozen rules"):
        gpu.collect(client, data, out)
    assert len(calls) == 18
    frozen.write_bytes(archived)
    with pytest.raises(ValueError, match="Protocol"):
        gpu.collect(client, {**data, "reviewer": "other"}, out)
    entry = gpu.read(out / "docs-1-rules.json")
    entry["answer"]["rules"] = "modified"
    gpu.save(out / "docs-1-rules.json", entry)
    with pytest.raises(ValueError, match="Changed"):
        gpu.collect(client, data, out)
    with pytest.raises(ValueError, match="Changed"):
        gpu.evaluate(out)


def test_pinned_input_and_reviewer_checks(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "HERE", tmp_path)
    source = {"commit": "pinned", "path": "logic.py"}
    gpu.save(tmp_path / "case-inputs.json", {"source": source, "cases": [
        {"id": str(i), "function": "_gpu_cost_basis", "kwargs": {}} for i in range(4)
    ]})
    script = SimpleNamespace(model="author", title="Example", revision="lesson", files=["logic.py"], scenes=[])
    monkeypatch.setattr(gpu.LessonScript, "model_validate_json", lambda raw: script)
    Path("script.json").write_text("{}")
    with pytest.raises(ValueError, match="distinct"):
        gpu.prepare(Path("script.json"), tmp_path, "author")
    live = {"logic.py": ["code"]}
    docs = ["# Intro", "## Benchmarking 2.0", "visible", "## Other", "excluded"]
    monkeypatch.setattr(gpu, "read_snapshot", lambda repo, rev, files:
                        {"logic.py": ["code"], "benchmark/README.md": docs} if rev == "pinned" else live)
    data = gpu.prepare(Path("script.json"), tmp_path, "reviewer")
    assert data["materials"]["docs"] == "## Benchmarking 2.0\nvisible"
    live["logic.py"] = ["changed"]
    with pytest.raises(ValueError, match="agree"):
        gpu.prepare(Path("script.json"), tmp_path, "reviewer")
