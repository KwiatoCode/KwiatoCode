"""Regression of exam formats, independent grading and persisted v1 content."""

from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
import json
import re
import pytest
from app.generation.exam_catalogue import EXAM_SKILLS, generate_exam_exercise, grade_exam
from app.generation.exam_full import generate_exam
from app.generation.exam_schemas import ExamGenerationRequest
from app.validation.service import validate_worksheet


@pytest.mark.parametrize("skill", list(EXAM_SKILLS))
@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_variants_have_one_correct_key_and_do_not_trust_stored_answers(skill, difficulty):
    for seed in [*range(20), 999999999]:
        task = generate_exam_exercise(skill, seed, difficulty)
        assert grade_exam(task, task.answer) == "CORRECT"
        forged = replace(task, answer="999999999", solution_steps=("Incorrect stored solution",))
        assert grade_exam(forged, task.answer) == "CORRECT"
        assert grade_exam(task, "") == "UNANSWERED"
        assert grade_exam(task, "eval(1+1)") == "UNRECOGNIZED"
        assert grade_exam(task, "1" * 301) == "UNRECOGNIZED"
        assert sum(p for _, p in task.rubric) == task.points
        if task.format == "CHOICE":
            values = [
                Fraction(task.parameters[f"{letter}_n"], task.parameters[f"{letter}_d"])
                for letter in "ABCD"
            ]
            assert len(set(values)) == 4
            assert [letter for letter in "ABCD" if grade_exam(task, letter) == "CORRECT"] == [
                task.answer
            ]
            assert len(re.findall(r"^[ABCD]\. ", task.statement, re.M)) == 4
        elif task.format == "TRUE_FALSE":
            assert [
                pair for pair in ("PP", "PF", "FP", "FF") if grade_exam(task, pair) == "CORRECT"
            ] == [task.answer]
            assert grade_exam(task, ";".join(task.answer.lower())) == "CORRECT"
        else:
            numbers = [Fraction(part) for part in task.answer.split(";")]
            equivalent = ";".join(f"{n.numerator * 7}/{n.denominator * 7}" for n in numbers)
            assert grade_exam(task, equivalent) == "CORRECT"
            wrong = ";".join(str(n + 1) for n in numbers)
            assert grade_exam(task, wrong) == "INCORRECT"
            assert "średnikiem" not in task.statement
            assert "Podaj m;b" not in task.statement


@pytest.mark.parametrize("skill", list(EXAM_SKILLS))
@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_every_single_family_can_produce_thirty_different_questions(skill, difficulty):
    worksheet = generate_exam(
        ExamGenerationRequest(
            topic="EXAM_MATHEMATICS",
            kind="WORKSHEET",
            difficulty=difficulty,
            count=30,
            duration_minutes=180,
            seed=87654321,
            skill_ids=[skill],
        )
    )
    assert len({q.statement for q in worksheet.questions}) == 30
    assert validate_worksheet(worksheet).status == "VERIFIED"


@pytest.mark.parametrize("seed", range(20))
def test_revenue_answer_is_global_maximum_of_admissible_sales_model(seed):
    task = generate_exam_exercise("optimize_revenue", seed, "P1")
    price, revenue = map(Fraction, task.answer.split(";"))
    p = task.parameters
    domain = range(p["base_quantity"] // p["step_drop"] + 1)
    possibilities = [
        ((p["base_price"] + x) * (p["base_quantity"] - p["step_drop"] * x), p["base_price"] + x)
        for x in domain
    ]
    assert (revenue, price) == max(possibilities)
    assert grade_exam(task, f"{price - p['base_price']};{revenue}") == "INCORRECT"
    assert grade_exam(task, f"{price};{revenue + 1}") == "INCORRECT"
    assert task.points == 4


def exam_v1_fingerprint():
    snapshots = []
    for skill in sorted(EXAM_SKILLS):
        for difficulty in ("P0", "P1"):
            worksheet = generate_exam(
                ExamGenerationRequest(
                    topic="EXAM_MATHEMATICS",
                    kind="WORKSHEET",
                    difficulty=difficulty,
                    count=1,
                    duration_minutes=180,
                    seed=17,
                    skill_ids=[skill],
                )
            )
            report = validate_worksheet(worksheet)
            assert report.status == "VERIFIED"
            snapshots.append(
                {
                    "worksheet": worksheet.model_dump(mode="json"),
                    "report": report.model_dump(mode="json"),
                }
            )
    raw = json.dumps(snapshots, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode("utf-8")).hexdigest()


def test_exam_v1_persisted_contract_is_frozen():
    # Includes statement, parameters, ID, answer, solution, rubric and report hashes
    # of all28families at both difficulties. Future content changes need a NEW
    # version and a reader for existing records, never a replacement of this hash.
    assert len(EXAM_SKILLS) == 28
    assert (
        exam_v1_fingerprint() == "7a3d17f8def981ad0d5c83bf2d6274e6f6bfacc6c12a9847b2904faa18184086"
    )
