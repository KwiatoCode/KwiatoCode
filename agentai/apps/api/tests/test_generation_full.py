"""Catalogue material acceptance on synthetic inputs and disposable SQLite only."""
from copy import deepcopy
from uuid import uuid4
import pytest
from pydantic import ValidationError
from app.generation.catalogue import AREAS, SKILLS
from app.generation.full import generate_curriculum
from app.generation.schemas import CurriculumGenerationRequest, parse_worksheet
from app.validation.service import validate_worksheet
from approval_samples import confirmation


def request(**changes):
    return CurriculumGenerationRequest.model_validate({"topic": "BASIC_MATHEMATICS", "kind": "WORKSHEET",
        "difficulty": "P1", "count": 13, "duration_minutes": 60, "seed": 2027,
        "skill_ids": list(SKILLS), **changes})


@pytest.mark.parametrize("skill", list(SKILLS))
@pytest.mark.parametrize("level", ["P0", "P1"])
def test_each_topic_generates_a_mathematically_checked_unapproved_material(skill, level):
    for seed in (0, 17, 999999999):
        sheet = generate_curriculum(request(skill_ids=[skill], count=1, difficulty=level, seed=seed))
        report = validate_worksheet(sheet)
        assert report.status == "VERIFIED", (skill, level, seed, report)
        assert report.approval_status == "UNAPPROVED"
        assert sheet.status == "REQUIRES_REVIEW"
        broken = sheet.model_dump()
        broken["questions"][0]["answer"] = "999999"
        assert validate_worksheet(parse_worksheet(broken)).status != "VERIFIED", skill
        broken = sheet.model_dump()
        broken["questions"][0]["solution_steps"] = ["Błędne rozwiązanie: pomiń obliczenia."]
        assert validate_worksheet(parse_worksheet(broken)).status == "REJECTED"


def test_mixed_selection_covers_all_areas_and_is_replayable():
    params = request(count=30)
    sheet = generate_curriculum(params)
    assert sheet == generate_curriculum(params)
    assert len({q.statement for q in sheet.questions}) == 30
    assert {SKILLS[q.verification_spec.skill][0] for q in sheet.questions[:13]} == set(AREAS)
    assert sheet.questions[:5] == generate_curriculum(request(count=5)).questions
    assert sheet.questions != generate_curriculum(request(count=30, seed=2028)).questions


@pytest.mark.parametrize("changes", [
    {"count": 31}, {"count": True}, {"count": "3"}, {"skill_ids": []},
    {"skill_ids": ["unknown"]}, {"skill_ids": ["fraction", "fraction"]},
    {"provider": "openai"}, {"seed": -1}, {"seed": 1000000000}, {"difficulty": "P2"},
])
def test_invalid_catalogue_requests_are_rejected(changes):
    with pytest.raises(ValidationError):
        request(**changes)


@pytest.mark.parametrize("field,value", [
    ("statement", "Oblicz coś innego."), ("skill_ids", ["catalog.unknown"]),
    ("assumptions", ["Fałszywa dziedzina."]), ("id", str(uuid4())),
])
def test_tampered_question_metadata_is_rejected(field, value):
    data = generate_curriculum(request(count=1, skill_ids=["fraction"])).model_dump()
    data["questions"][0][field] = value
    with pytest.raises(ValidationError):
        parse_worksheet(data)


def test_curriculum_material_roundtrip_review_and_separate_editions(student_client):
    catalogue = student_client.get("/generation/catalogue")
    assert catalogue.status_code == 200
    assert catalogue.headers["X-AgentAI-Service"] == "agentai-api"
    assert len(catalogue.json()["areas"]) == 13
    assert len(catalogue.json()["skills"]) == len(SKILLS)
    response = student_client.post("/generation/preview", json=request(count=30).model_dump())
    assert response.status_code == 200, response.text
    sheet = response.json()
    assert sheet["schema_version"] == "worksheet-v2"
    check = student_client.post("/generation/validate", json={"worksheet": sheet})
    assert check.status_code == 200 and check.json()["status"] == "VERIFIED"
    payload = {"request_id": str(uuid4()), "title": "Prywatny tytuł nauczyciela, klucz", "worksheet": sheet}
    first = student_client.post("/materials", json=payload)
    assert first.status_code == 201, first.text
    material = first.json()
    assert material["status"] == "DRAFT" and material["content"]["approval"] is None
    assert student_client.post("/materials", json=payload).json() == material
    path = f"/materials/{material['id']}"
    assert student_client.get(path).json() == material
    assert student_client.get(path + "/editions/student").status_code == 409
    approved = student_client.post(path + "/approve", json=confirmation(material))
    assert approved.status_code == 200, approved.text
    student = student_client.get(path + "/editions/student")
    teacher = student_client.get(path + "/editions/teacher")
    assert student.status_code == teacher.status_code == 200
    assert student.json()["title"] == "Matematyka — karta pracy"
    assert len(student.json()["questions"]) == len(teacher.json()["questions"]) == 30
    assert payload["title"] not in student.text
    assert all(set(q) == {"number", "statement", "points"} for q in student.json()["questions"])
    assert all("answer" in q and "solution_steps" in q for q in teacher.json()["questions"])
    bad = deepcopy(payload)
    bad["request_id"] = str(uuid4())
    bad["worksheet"]["questions"][0]["answer"] = "999999"
    rejected = student_client.post("/materials", json=bad).json()
    assert rejected["validation_status"] != "VERIFIED"
    assert student_client.post(f"/materials/{rejected['id']}/approve", json=confirmation(rejected)).status_code == 409

def test_changed_rubric_is_not_automatically_verified():
    data = generate_curriculum(request(count=1, skill_ids=["fraction"])).model_dump()
    data["questions"][0]["scoring_rubric"][0]["criterion"] = "Punkt za dowolny wynik."
    assert validate_worksheet(parse_worksheet(data)).status == "REQUIRES_REVIEW"


def test_small_family_cap_is_explicit_and_mixed_material_uses_other_topics():
    with pytest.raises(ValueError, match="wariant"):
        generate_curriculum(request(count=4, skill_ids=["space_lines"]))
    sheet = generate_curriculum(request(count=30, skill_ids=["space_lines", "fraction"]))
    assert len(sheet.questions) == len({q.statement for q in sheet.questions}) == 30
    assert sum(q.verification_spec.skill == "space_lines" for q in sheet.questions) == 3