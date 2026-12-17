import ast
from pathlib import Path
import pytest
from pydantic import ValidationError
from app.validation.report import MathReport, ValidationRequest
from app.validation.service import validate_question, validate_worksheet
from validation_samples import sample


@pytest.mark.parametrize("field,value", [
    ("status", "READY"), ("approval_status", "APPROVED"), ("validator_version", "fake"),
    ("worksheet_hash", "short"), ("secret", "forbidden"),
])
def test_report_does_not_allow_forged_envelope(field, value):
    report = validate_worksheet(sample()).model_dump()
    report[field] = value
    with pytest.raises(ValidationError):
        MathReport.model_validate(report)


def test_false_verified_and_reordered_checks_rejected():
    for change in ("check", "order", "id", "number"):
        data = validate_worksheet(sample()).model_dump()
        if change == "check":
            data["results"][0]["checks"][0]["status"] = "FAILED"
        elif change == "order":
            data["results"][0]["checks"].reverse()
        elif change == "id":
            data["results"][1]["question_id"] = data["results"][0]["question_id"]
        else:
            data["results"][0]["number"] = 2
        with pytest.raises(ValidationError):
            MathReport.model_validate(data)


def test_structural_overrides_and_model_copy_cannot_bypass_checks():
    q = sample().questions[0]
    with pytest.raises(ValidationError):
        validate_question(q.model_copy(update={"validator_status": "VERIFIED"}))
    with pytest.raises(ValidationError):
        ValidationRequest.model_validate({"worksheet": sample().model_dump(), "status": "VERIFIED"})


def test_solver_does_not_call_generator_or_execute_strings():
    for path in Path("app/validation").glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert node.module not in ("app.generation.linear", "app.generation.service", "app.questions.metadata")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in ("eval", "exec", "compile")
