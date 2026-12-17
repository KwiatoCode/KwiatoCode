import re
import pytest
from app.generation.schemas import GenerationRequest, MockWorksheet
from app.generation.service import generate_preview
from app.questions.models import Question
from tools.question_contract import render_schema, render_types
from tools.generator_contract import render


def request(**changes):
    return GenerationRequest.model_validate({"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET",
        "difficulty": "P1", "count": 10, "duration_minutes": 30, "seed": 2027, **changes})


@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_metadata_matches_all_2000_template_statements(difficulty):
    for seed in range(100):
        sheet = generate_preview(request(seed=seed, difficulty=difficulty))
        assert MockWorksheet.model_validate_json(sheet.model_dump_json()) == sheet
        assert len({q.id for q in sheet.questions}) == 10
        for q in sheet.questions:
            match = re.fullmatch(r"Rozwiąż równanie: (-?\d*)x ([+-]) (\d+) = (-?\d+)\.",
                                 q.statement.replace("−", "-"))
            assert match
            a, sign, b, c = match.groups()
            assert q.verification_spec.a == int(a or "1")
            assert q.verification_spec.b == int(b) * (1 if sign == "+" else -1)
            assert q.verification_spec.c == int(c)
            assert q.schema_version == "question-v1"
            assert q.validator_status == "REQUIRES_REVIEW"


def test_identity_does_not_depend_on_count_or_planned_time():
    full = generate_preview(request())
    assert full.questions[:3] == generate_preview(request(count=3)).questions
    assert full.questions == generate_preview(request(duration_minutes=5)).questions
    assert full.questions[0].statement == "Rozwiąż równanie: 3x + 3 = 33."
    assert full.questions[0].id == "60c67ff3-e84c-5d5d-9198-6657a244b580"


def test_single_question_type_is_used_by_transport_and_generated_types():
    schema = MockWorksheet.model_json_schema()
    assert schema["properties"]["questions"]["items"]["$ref"] == "#/$defs/Question"
    assert 'import type { Question } from "./question-contract"' in render()
    assert 'export type MockQuestion = Question;' in render()
    assert 'validator_version: null;' in render_types()
    assert 'skill_ids: ("linear-equations.one-step" | "linear-equations.two-step")[];' in render_types()
    assert '"$schema": "https://json-schema.org/draft/2020-12/schema"' in render_schema()
    assert Question.model_json_schema()["additionalProperties"] is False
