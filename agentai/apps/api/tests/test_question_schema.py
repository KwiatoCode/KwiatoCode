"""Structural gates reject invented metadata, not every possible wrong answer."""
from copy import deepcopy
import pytest
from pydantic import ValidationError
from app.generation.schemas import GenerationRequest, MockWorksheet
from app.generation.service import generate_preview
from app.questions.models import Question


def example():
    return generate_preview(GenerationRequest(topic="LINEAR_EQUATIONS", kind="WORKSHEET",
        difficulty="P1", count=5, duration_minutes=15, seed=2027)).model_dump()


@pytest.mark.parametrize("path,value", [
    (("schema_version",), "question-v999"), (("id",), "broken"),
    (("id",), "11111111-1111-5111-8111-111111111111"),
    (("number",), True), (("number",), 0), (("number",), "1"),
    (("difficulty",), "P4"), (("difficulty",), "P0"),
    (("skill_ids",), ["CKE.fake"]), (("skill_ids",), []),
    (("answer_type",), "CODE"), (("statement",), "  "),
    (("statement",), "Rozwiąż równanie: 3x + 3 = 34."),
    (("answer",), "  "), (("answer",), "x" * 81),
    (("solution_steps",), [" "]), (("solution_steps",), ["x" * 251]),
    (("solution_steps",), []), (("points",), 1), (("estimated_minutes",), 0),
    (("assumptions",), []), (("assumptions",), ["x ∈ ℤ"]),
    (("source_kind",), "OFFICIAL"), (("source_refs",), ["https://example.com"]),
    (("template_version",), "unknown"), (("validator_status",), "VERIFIED"),
    (("validator_version",), "invented"), (("review_reason",), "VALIDATED"),
    (("verification_spec", "a"), 0), (("verification_spec", "a"), True),
    (("verification_spec", "a"), "3"), (("verification_spec", "b"), 0),
    (("verification_spec", "c"), 1000000), (("verification_spec", "domain"), "INTEGER"),
    (("verification_spec", "code"), "__import__('os')"),
    (("scoring_rubric",), [{"criterion": "Test", "points": 1}]),
    (("scoring_rubric",), [{"criterion": " ", "points": 2}]),
    (("secret",), "must not pass"),
])
def test_reject_bad_question(path, value):
    data = deepcopy(example()["questions"][0])
    target = data
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        Question.model_validate(data)


def test_every_question_field_is_required():
    data = example()["questions"][0]
    for key in data:
        with pytest.raises(ValidationError):
            Question.model_validate({k: v for k, v in data.items() if k != key})


def test_structure_is_not_mathematical_verification():
    data = example()["questions"][0]
    data["answer"] = "x = 999"  # Deliberately wrong but well-formed.
    parsed = Question.model_validate(data)
    assert parsed.validator_status == "REQUIRES_REVIEW"
    assert parsed.validator_version is None


@pytest.mark.parametrize("change", ["count", "points", "time", "duplicate", "sequence", "version"])
def test_worksheet_invariants(change):
    data = example()
    if change == "count":
        data["questions"].pop()
    if change == "points":
        data["total_points"] += 1
    if change == "time":
        data["estimated_minutes"] += 1
    if change == "duplicate":
        data["questions"][1] = {**data["questions"][0], "number": 2}
    if change == "sequence":
        data["questions"][0]["number"] = 2
    if change == "version":
        data["schema_version"] = "mock-v1"
    with pytest.raises(ValidationError):
        MockWorksheet.model_validate(data)
