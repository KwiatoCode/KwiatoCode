"""Synthetic curriculum grading and legacy-plan compatibility in temporary SQLite."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.assessments.inputs import AssessmentCreate
from app.db.models import Assessment
from app.generation.catalogue import SKILLS
from app.validation.service import fingerprint
from approval_samples import confirmation
from assessment_samples import setup_assessment


@pytest.fixture(autouse=True)
def block_paid_model(monkeypatch):
    blocked = Mock(side_effect=AssertionError("Curriculum progress must not contact a model"))
    monkeypatch.setattr("app.ai_live.execution.send_response", blocked)
    monkeypatch.setattr("app.tutoring.ai.send_response", blocked)
    yield
    blocked.assert_not_called()


def curriculum_material(client, skills, count=30):
    preview = client.post(
        "/generation/preview",
        json={
            "topic": "BASIC_MATHEMATICS",
            "kind": "WORKSHEET",
            "difficulty": "P1",
            "count": count,
            "duration_minutes": 180,
            "seed": 2081,
            "skill_ids": skills,
        },
    )
    assert preview.status_code == 200, preview.text
    draft = client.post(
        "/materials",
        json={
            "request_id": str(uuid4()),
            "title": "SYNTHETIC curriculum integration",
            "worksheet": preview.json(),
        },
    )
    assert draft.status_code == 201, draft.text
    approved = client.post(
        f"/materials/{draft.json()['id']}/approve", json=confirmation(draft.json())
    )
    assert approved.status_code == 200, approved.text
    return approved.json()


def answers_for(student, material):
    return {
        "request_id": str(uuid4()),
        "student_id": student["id"],
        "material_id": material["id"],
        "expected_hash": confirmation(material)["expected_hash"],
        "confirmed": True,
        "answers": [
            {
                "question_id": q["id"],
                "answer": q["answer"],
                "assistance": "INDEPENDENT",
                "seconds": 10,
                "error_kind": "UNKNOWN",
            }
            for q in material["content"]["worksheet"]["questions"]
        ],
    }


def student_progress(client, student):
    response = client.get(f"/students/{student['id']}/progress")
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    return response.json()


def plan_request(student):
    return {
        "request_id": str(uuid4()),
        "student_id": student["id"],
        "start_date": "2026-10-01",
        "weeks": 2,
        "minutes_per_week": 60,
        "confirmed": True,
    }


def test_thirty_question_curriculum_grades_history_idempotence_and_dynamic_progress(student_client):
    client = student_client
    student, _, _ = setup_assessment(client)
    chosen = [
        "fraction",
        "system",
        "circle",
        "quadratic",
        "arithmetic_sum",
        "mean",
        "trig_identity",
    ]
    material = curriculum_material(client, chosen)
    data = answers_for(student, material)
    data["answers"][0].update(
        answer="999999", assistance="HINT", seconds=30, error_kind="CALCULATION"
    )
    data["answers"][1].update(answer="", assistance="UNKNOWN", seconds=None)
    data["answers"][2].update(answer="sqrt(2)", assistance="GUIDED", seconds=None)
    data["answers"][3].update(seconds=0)
    response = client.post("/assessments", json=data)
    assert response.status_code == 201, response.text
    first = response.json()
    assert first["report"]["evaluator_version"] == "curriculum-answers-v1"
    assert [item["grade"] for item in first["report"]["items"]] == [
        "INCORRECT",
        "UNANSWERED",
        "UNRECOGNIZED",
        *(["CORRECT"] * 27),
    ]
    assert len(first["report"]["items"]) == 30
    assert {item["skill_id"] for item in first["report"]["items"]} == {
        "catalog." + skill for skill in chosen
    }
    repeated = client.post("/assessments", json=data)
    assert repeated.status_code == 200 and repeated.json() == first
    assert client.get("/assessments/" + first["id"]).json() == first
    history = client.get(
        "/assessments", params={"material_id": material["id"], "student_id": student["id"]}
    )
    assert history.status_code == 200 and history.json()["total"] == 1
    assert history.json()["items"] == [first]
    assert client.get("/materials/" + material["id"]).json() == material

    progress = student_progress(client, student)
    assert len(progress["assessments"]) == 1 and not progress["has_older_records"]
    skills = {row["skill_id"]: row for row in progress["skills"]}
    assert set(skills) == {
        "linear-equations.one-step",
        "linear-equations.two-step",
        *("catalog." + s for s in chosen),
    }
    assert (
        skills["linear-equations.one-step"]["total"]
        == skills["linear-equations.two-step"]["total"]
        == 0
    )

    def total(field):
        return sum(row[field] for row in skills.values())

    assert (
        total("total"),
        total("correct"),
        total("incorrect"),
        total("unanswered"),
        total("unrecognized"),
    ) == (30, 27, 1, 1, 1)
    assert (
        total("independent_correct"),
        total("independent"),
        total("hinted"),
        total("guided"),
        total("assistance_unknown"),
    ) == (27, 27, 1, 1, 1)
    assert total("timed") == 28
    assert sum(row["seconds_total"] or 0 for row in skills.values()) == 290
    for skill, row in skills.items():
        selected = [
            q for q in material["content"]["worksheet"]["questions"] if q["skill_ids"] == [skill]
        ]
        assert row["total"] == len(selected)
        if skill.startswith("catalog."):
            assert skill.removeprefix("catalog.") in SKILLS

    second_request = answers_for(student, material)
    second_response = client.post("/assessments", json=second_request)
    assert second_response.status_code == 201, second_response.text
    assert second_response.json()["id"] != first["id"]
    progress = student_progress(client, student)
    assert len(progress["assessments"]) == 2
    assert sum(row["total"] for row in progress["skills"]) == 60
    assert sum(row["correct"] for row in progress["skills"]) == 57
    assert client.get("/assessments/" + first["id"]).json() == first
    conflict = deepcopy(data)
    conflict["answers"][0]["answer"] = "0"
    assert client.post("/assessments", json=conflict).status_code == 409
    assert client.get("/assessments", params={"material_id": material["id"]}).json()["total"] == 2


def test_legacy_plan_filters_before_window_and_retains_older_linear_evidence(
    student_client, db_engine
):
    client = student_client
    student, _, legacy_request = setup_assessment(client)
    legacy_response = client.post("/assessments", json=legacy_request)
    assert legacy_response.status_code == 201, legacy_response.text
    legacy = legacy_response.json()
    before_request = plan_request(student)
    before_response = client.post("/study-plans", json=before_request)
    assert before_response.status_code == 201, before_response.text
    before = before_response.json()
    assert before["content"]["basis"]["assessment_ids"] == [legacy["id"]]

    material = curriculum_material(client, ["fraction"])
    curriculum_response = client.post("/assessments", json=answers_for(student, material))
    assert curriculum_response.status_code == 201, curriculum_response.text
    curriculum = curriculum_response.json()
    # Clone only an API-produced synthetic record in this fixture's disposable DB.
    # Each clone gets an independent request identity and matching request hash;
    # worksheet, approval snapshot and independently recomputable grade stay valid.
    with Session(db_engine) as session:
        old = session.get(Assessment, UUID(legacy["id"]))
        prototype = session.get(Assessment, UUID(curriculum["id"]))
        old.created_at = datetime(2026, 9, 1, tzinfo=timezone.utc)
        prototype.created_at = datetime(2026, 9, 2, tzinfo=timezone.utc)
        for index in range(50):
            ident = uuid4()
            content = deepcopy(prototype.content)
            content["request"]["request_id"] = str(ident)
            request = AssessmentCreate.model_validate(content["request"])
            session.add(
                Assessment(
                    id=ident,
                    owner_id=prototype.owner_id,
                    student_id=prototype.student_id,
                    material_id=prototype.material_id,
                    request_hash=fingerprint(request),
                    content=content,
                    created_at=prototype.created_at + timedelta(seconds=index + 1),
                )
            )
        session.commit()

    progress = student_progress(client, student)
    assert progress["window_limit"] == 50 and progress["has_older_records"] is True
    assert len(progress["assessments"]) == 50
    assert legacy["id"] not in {row["id"] for row in progress["assessments"]}
    assert {row["report"]["evaluator_version"] for row in progress["assessments"]} == {
        "curriculum-answers-v1"
    }
    skills = {row["skill_id"]: row for row in progress["skills"]}
    assert set(skills) == {
        "linear-equations.one-step",
        "linear-equations.two-step",
        "catalog.fraction",
    }
    assert skills["catalog.fraction"]["total"] == 1500
    assert skills["catalog.fraction"]["correct"] == 1500
    assert skills["catalog.fraction"]["independent_correct"] == 1500
    assert skills["catalog.fraction"]["seconds_total"] == 15000
    assert skills["linear-equations.two-step"]["total"] == 0
    history = client.get(
        "/assessments", params={"material_id": material["id"], "student_id": student["id"]}
    )
    assert history.status_code == 200 and history.json()["total"] == 51

    after_request = plan_request(student)
    after_response = client.post("/study-plans", json=after_request)
    assert after_response.status_code == 201, after_response.text
    after = after_response.json()
    basis = after["content"]["basis"]
    assert basis["assessment_ids"] == [legacy["id"]]
    assert basis["has_older_records"] is False
    assert basis["skills"] == before["content"]["basis"]["skills"]
    assert sum(row["total"] for row in basis["skills"]) == 5
    assert len(basis["skills"]) == 2 and all(
        row["skill_id"].startswith("linear-equations.") for row in basis["skills"]
    )
    assert after["content"]["algorithm_version"] == "linear-review-v1"
    assert client.post("/study-plans", json=after_request).json() == after
    assert client.post("/study-plans", json=before_request).json() == before
    plans = client.get("/study-plans", params={"student_id": student["id"]})
    assert plans.status_code == 200 and plans.json()["total"] == 2
    assert {row["id"]: row for row in plans.json()["items"]}[before["id"]] == before


def test_curriculum_only_history_does_not_claim_legacy_plan_evidence(student_client):
    client = student_client
    student, _, _ = setup_assessment(client)
    material = curriculum_material(client, ["mean"], count=2)
    saved = client.post("/assessments", json=answers_for(student, material))
    assert saved.status_code == 201, saved.text
    response = client.post("/study-plans", json=plan_request(student))
    assert response.status_code == 201, response.text
    plan = response.json()["content"]
    assert plan["basis"]["assessment_ids"] == []
    assert plan["basis"]["has_older_records"] is False
    assert len(plan["basis"]["skills"]) == 2
    assert all(row["total"] == 0 for row in plan["basis"]["skills"])
    assert {session["activity"] for session in plan["sessions"]} == {"CHECK"}
    assert sum(row["total"] for row in student_progress(client, student)["skills"]) == 2
