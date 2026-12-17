"""Exam-practice API acceptance: synthetic fixtures, no provider or live database."""

from copy import deepcopy
from uuid import uuid4
from unittest.mock import Mock
import pytest
from pydantic import ValidationError
from app.generation.catalogue import AREAS
from app.generation.exam_catalogue import EXAM_SKILLS
from app.generation.exam_full import generate_exam
from app.generation.exam_schemas import ExamGenerationRequest
from app.generation.schemas import parse_worksheet
from app.validation.service import validate_worksheet
from approval_samples import confirmation
from assessment_samples import setup_assessment


def parameters(**changes):
    return ExamGenerationRequest.model_validate(
        {
            "topic": "EXAM_MATHEMATICS",
            "kind": "WORKSHEET",
            "difficulty": "P1",
            "count": 28,
            "duration_minutes": 120,
            "seed": 2079,
            "skill_ids": list(EXAM_SKILLS),
            **changes,
        }
    )


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    blocked = Mock(side_effect=AssertionError("Exam generator cannot call paid AI"))
    monkeypatch.setattr("app.ai_live.execution.send_response", blocked)
    monkeypatch.setattr("app.tutoring.ai.send_response", blocked)
    yield
    blocked.assert_not_called()


@pytest.mark.parametrize("skill", list(EXAM_SKILLS))
@pytest.mark.parametrize("level", ["P0", "P1"])
def test_each_exam_family_is_independently_verified_but_unapproved(skill, level):
    for seed in (0, 37, 999999999):
        request = parameters(skill_ids=[skill], count=1, difficulty=level, seed=seed)
        worksheet = generate_exam(request)
        report = validate_worksheet(worksheet)
        assert report.status == "VERIFIED", (skill, seed, report)
        assert report.approval_status == "UNAPPROVED"
        assert worksheet.status == "REQUIRES_REVIEW"
        question = worksheet.questions[0]
        bad = worksheet.model_dump()
        wrong = (
            ";".join("999999999" for _ in question.answer.split(";"))
            if question.answer_type == "OPEN"
            else next(
                text
                for text in (
                    ["A", "B", "C", "D"]
                    if question.answer_type == "CHOICE"
                    else ["PP", "PF", "FP", "FF"]
                )
                if text != question.answer
            )
        )
        bad["questions"][0]["answer"] = wrong
        assert validate_worksheet(parse_worksheet(bad)).status == "REJECTED"
        bad = worksheet.model_dump()
        bad["questions"][0]["solution_steps"] = ["Pomiń uzasadnienie i przyjmij wynik."]
        assert validate_worksheet(parse_worksheet(bad)).status == "REJECTED"
        bad = worksheet.model_dump()
        bad["questions"][0]["scoring_rubric"][0]["criterion"] = "Pełne punkty za dowolną odpowiedź."
        assert validate_worksheet(parse_worksheet(bad)).status == "REQUIRES_REVIEW"


def test_mixed_exam_selection_is_broad_unique_and_reproducible():
    request = parameters(count=30)
    sheet = generate_exam(request)
    assert sheet == generate_exam(request)
    assert len({q.statement for q in sheet.questions}) == 30
    assert {EXAM_SKILLS[q.verification_spec.skill][0] for q in sheet.questions[:13]} == set(AREAS)
    assert {q.answer_type for q in sheet.questions} == {"CHOICE", "TRUE_FALSE", "OPEN"}
    assert sheet.questions[:10] == generate_exam(parameters(count=10)).questions
    assert sheet.questions != generate_exam(parameters(count=30, seed=2080)).questions
    assert max(q.points for q in sheet.questions) <= 4
    assert all(q.points == sum(r.points for r in q.scoring_rubric) for q in sheet.questions)


@pytest.mark.parametrize(
    "change",
    [
        {"count": 31},
        {"count": True},
        {"seed": -1},
        {"skill_ids": []},
        {"skill_ids": ["fraction"]},
        {"skill_ids": ["unknown"]},
        {"provider": "openai"},
        {"difficulty": "P2"},
    ],
)
def test_exam_request_is_bounded(change):
    with pytest.raises(ValidationError):
        parameters(**change)


@pytest.mark.parametrize(
    "field,value",
    [
        ("statement", "Inne pytanie."),
        ("answer_type", "LONG"),
        ("points", 4),
        ("skill_ids", ["catalog.fraction"]),
        ("id", str(uuid4())),
    ],
)
def test_changed_canonical_question_cannot_be_saved(field, value):
    sheet = generate_exam(parameters(count=28)).model_dump()
    choice = next(q for q in sheet["questions"] if q["answer_type"] == "CHOICE")
    choice[field] = value
    with pytest.raises(ValidationError):
        parse_worksheet(sheet)


def test_exam_material_export_answers_and_progress_roundtrip(student_client):
    client = student_client
    catalogue = client.get("/generation/exam-catalogue")
    assert catalogue.status_code == 200
    assert catalogue.json()["scope"] == "EXAM_PRACTICE"
    assert len(catalogue.json()["areas"]) == 13 and len(catalogue.json()["skills"]) == 28
    assert {s["format"] for s in catalogue.json()["skills"]} == {"CHOICE", "TRUE_FALSE", "OPEN"}
    assert (
        client.get("/generation/exam-catalogue", headers={"X-AgentAI-Internal": "bad"}).status_code
        == 403
    )
    request = parameters(count=30).model_dump()
    preview = client.post("/generation/preview", json=request)
    assert preview.status_code == 200, preview.text
    worksheet = preview.json()
    draft = client.post(
        "/materials",
        json=dict(request_id=str(uuid4()), title="PRIVATE exam review", worksheet=worksheet),
    )
    assert draft.status_code == 201, draft.text
    material = draft.json()
    path = f"/materials/{material['id']}"
    assert material["status"] == "DRAFT" and material["validation_status"] == "VERIFIED"
    assert client.get(path + "/editions/student").status_code == 409
    ready = client.post(path + "/approve", json=confirmation(material))
    assert ready.status_code == 200, ready.text
    material = ready.json()
    student = client.get(path + "/editions/student")
    teacher = client.get(path + "/editions/teacher")
    assert student.status_code == teacher.status_code == 200
    assert student.json()["title"] == "Matematyka — zadania maturalne"
    assert "PRIVATE" not in student.text and "verification_spec" not in student.text
    assert len(student.json()["questions"]) == 30
    assert all(set(q) == {"number", "statement", "points"} for q in student.json()["questions"])
    assert all("solution_steps" in q for q in teacher.json()["questions"])
    profile, _, legacy = setup_assessment(client)
    assert client.post("/assessments", json=legacy).status_code == 201
    answers = dict(
        request_id=str(uuid4()),
        student_id=profile["id"],
        material_id=material["id"],
        expected_hash=confirmation(material)["expected_hash"],
        confirmed=True,
        answers=[
            dict(
                question_id=q["id"],
                answer=q["answer"],
                assistance="INDEPENDENT",
                seconds=30,
                error_kind="UNKNOWN",
            )
            for q in worksheet["questions"]
        ],
    )
    response = client.post("/assessments", json=answers)
    assert response.status_code == 201, response.text
    report = response.json()["report"]
    assert report["evaluator_version"] == "exam-answers-v1"
    assert all(item["grade"] == "CORRECT" for item in report["items"])
    assert "awarded_points" not in response.text
    assert client.post("/assessments", json=answers).status_code == 200
    assert client.get("/assessments/" + response.json()["id"]).json() == response.json()
    progress = client.get(f"/students/{profile['id']}/progress")
    assert progress.status_code == 200, progress.text
    assert (
        sum(s["total"] for s in progress.json()["skills"] if s["skill_id"].startswith("exam."))
        == 30
    )
    assert len(progress.json()["assessments"]) == 2
    corrupted = deepcopy(worksheet)
    corrupted["questions"][0]["answer"] = "Nie wiem"
    bad = client.post(
        "/materials",
        json=dict(request_id=str(uuid4()), title="Synthetic invalid", worksheet=corrupted),
    )
    assert bad.status_code == 201 and bad.json()["validation_status"] != "VERIFIED"
    assert (
        client.post(
            f"/materials/{bad.json()['id']}/approve", json=confirmation(bad.json())
        ).status_code
        == 409
    )
