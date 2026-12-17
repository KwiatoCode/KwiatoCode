import json
from uuid import UUID, uuid4
import pytest
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.editions.models import StudentEdition, TeacherEdition
from approval_samples import confirmation
from material_samples import material_payload


def approved(client):
    body = material_payload(title="PRIVATE-TITLE-Łą x = 10")
    draft = client.post("/materials", json=body).json()
    ready = client.post(f"/materials/{draft['id']}/approve", json=confirmation(draft))
    assert ready.status_code == 200
    return ready.json()


def test_separate_editions_keep_only_whitelisted_fields_and_do_not_write(student_client):
    ready = approved(student_client)
    base = f"/materials/{ready['id']}/editions"
    student = student_client.get(base + "/student")
    teacher = student_client.get(base + "/teacher")
    assert student.status_code == teacher.status_code == 200
    assert student.headers["cache-control"] == teacher.headers["cache-control"] == "no-store"
    pupil = StudentEdition.model_validate(student.json())
    tutor = TeacherEdition.model_validate(teacher.json())
    assert len(pupil.questions) == len(tutor.questions) == 5
    assert pupil.total_points == tutor.total_points == 10
    for p, t, source in zip(pupil.questions, tutor.questions, ready["content"]["worksheet"]["questions"], strict=True):
        assert p.model_dump() == {key: source[key] for key in ("number", "statement", "points")}
        assert p.statement == t.statement and t.answer == source["answer"]
        assert t.solution_steps == source["solution_steps"]
    for forbidden in ("PRIVATE-TITLE", "answer", "solution_steps", "scoring_rubric", "verification_spec",
                      "computed_answer", "seed", "content_hash", "owner_id", "LOCAL_TUTOR"):
        assert forbidden not in student.text
    assert tutor.title == ready["title"] and pupil.title != ready["title"]
    assert student_client.get(f"/materials/{ready['id']}").json() == ready


@pytest.mark.parametrize("audience", ["student", "teacher"])
def test_draft_token_query_unknown_and_method_boundaries(student_client, audience):
    draft = student_client.post("/materials", json=material_payload()).json()
    path = f"/materials/{draft['id']}/editions/{audience}"
    assert student_client.get(path).status_code == 409
    assert student_client.get(path + "?answers=1").status_code == 400
    assert student_client.get(path, headers={"X-AgentAI-Internal": "bad"}).status_code == 403
    assert student_client.get(f"/materials/{uuid4()}/editions/{audience}").status_code == 404
    assert student_client.post(path, json={}).status_code == 405


@pytest.mark.parametrize("audience", ["student", "teacher"])
def test_corrupted_approved_content_is_not_issued(student_client, db_engine, audience):
    ready = approved(student_client)
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(ready["id"]))
        row.title = "Tampered with after approval"
        session.commit()
    response = student_client.get(f"/materials/{ready['id']}/editions/{audience}")
    assert response.status_code == 503 and "Tampered" not in response.text


def test_student_schema_has_no_solution_even_in_nested_definitions():
    schema = json.dumps(StudentEdition.model_json_schema())
    assert all(word not in schema for word in ("answer", "solution_steps", "seed", "scoring_rubric", "verification_spec"))


@pytest.mark.parametrize("audience", ["student", "teacher"])
def test_other_owner_cannot_read_either_edition(student_client, db_engine, audience):
    from app.db.models import User
    ready = approved(student_client)
    with Session(db_engine) as session:
        foreign = User(id=uuid4(), display_name="Other synthetic owner", is_active=True)
        session.add(foreign)
        session.flush()
        row = session.get(GeneratedArtifact, UUID(ready["id"]))
        row.owner_id = foreign.id
        session.commit()
    result = student_client.get(f"/materials/{ready['id']}/editions/{audience}")
    assert result.status_code == 404 and "PRIVATE-TITLE" not in result.text
