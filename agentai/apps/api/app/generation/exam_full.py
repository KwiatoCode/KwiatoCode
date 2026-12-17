"""Original exam-practice materials, distinct from an official CKE paper."""

from hashlib import sha256
from app.generation.catalogue import AREAS
from app.generation.exam_catalogue import EXAM_SKILLS, generate_exam_exercise
from app.generation.exam_schemas import ExamGenerationRequest, ExamWorksheet
from app.questions.exam import ExamQuestion, ExamSpec, exam_id
from app.questions.models import ScoringCriterion


def make_exam_question(skill: str, seed: int, difficulty: str, number: int) -> ExamQuestion:
    exercise = generate_exam_exercise(skill, seed, difficulty)
    spec = ExamSpec.model_validate(
        dict(
            kind="EXAM",
            skill=skill,
            seed=seed,
            difficulty=difficulty,
            parameters=exercise.parameters,
        )
    )
    return ExamQuestion(
        schema_version="question-v3",
        id=exam_id(spec),
        number=number,
        difficulty=spec.difficulty,
        skill_ids=["exam." + skill],
        answer_type=exercise.format,
        statement=exercise.statement,
        answer=exercise.answer,
        solution_steps=list(exercise.solution_steps),
        points=exercise.points,
        scoring_rubric=[
            ScoringCriterion(criterion=text, points=points) for text, points in exercise.rubric
        ],
        estimated_minutes=exercise.estimated_minutes,
        assumptions=[],
        verification_spec=spec,
        source_kind="ORIGINAL",
        source_refs=[],
        template_version="exam-v1",
        validator_status="REQUIRES_REVIEW",
        validator_version=None,
        review_reason="NOT_YET_VALIDATED",
    )


def generate_exam(data: ExamGenerationRequest) -> ExamWorksheet:
    by_area = {
        area: sorted(
            [key for key in data.skill_ids if EXAM_SKILLS[key][0] == area],
            key=lambda key: sha256(f"{data.seed}|{key}".encode()).digest(),
        )
        for area in AREAS
    }
    area_order = sorted(
        AREAS, key=lambda area: sha256(f"{data.seed}|area|{area}".encode()).digest()
    )
    ordered: list[str] = []
    while any(by_area.values()):
        for area in area_order:
            if by_area[area]:
                ordered.append(by_area[area].pop(0))
    questions: list[ExamQuestion] = []
    seen: set[str] = set()
    for index in range(data.count):
        skill = ordered[index % len(ordered)]
        for attempt in range(500):
            seed = (
                int.from_bytes(
                    sha256(f"exam-v1|{data.seed}|{index}|{skill}|{attempt}".encode()).digest()[:8]
                )
                % 1000000000
            )
            question = make_exam_question(skill, seed, data.difficulty, index + 1)
            if question.statement not in seen:
                break
        else:
            raise ValueError(
                "Nie znaleziono kolejnego różnego wariantu. Zmień numer zestawu lub dodaj temat."
            )
        questions.append(question)
        seen.add(question.statement)
    title = (
        "Matematyka — zadania maturalne"
        if len(ordered) > 1
        else EXAM_SKILLS[ordered[0]][1] + " — zadania maturalne"
    )
    return ExamWorksheet(
        schema_version="worksheet-v3",
        template_version="exam-v1",
        provider="exam",
        status="REQUIRES_REVIEW",
        title=title[:150],
        parameters=data,
        total_points=sum(q.points for q in questions),
        estimated_minutes=sum(q.estimated_minutes for q in questions),
        questions=questions,
    )
