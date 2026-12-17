"""Deterministic, bounded material generation across the topic catalogue."""
from hashlib import sha256

from app.generation.catalogue import AREAS, FAMILY_LIMITS, SKILLS, answer_for, generate_exercise
from app.generation.schemas import CurriculumGenerationRequest, CurriculumWorksheet
from app.questions.curriculum import CurriculumQuestion, CurriculumSpec, curriculum_id, curriculum_statement
from app.questions.models import ScoringCriterion


def make_catalogue_question(skill: str, seed: int, difficulty: str, number: int) -> CurriculumQuestion:
    exercise = generate_exercise(skill, seed, difficulty)
    spec = CurriculumSpec.model_validate({"kind": "CURRICULUM", "skill": skill,
        "seed": seed, "difficulty": difficulty, "parameters": exercise.parameters})
    p0 = difficulty == "P0"
    return CurriculumQuestion(
        schema_version="question-v2", id=curriculum_id(spec), number=number,
        difficulty=spec.difficulty, skill_ids=["catalog." + skill], answer_type="SHORT",
        statement=curriculum_statement(exercise.statement, exercise.answer_format),
        answer=answer_for(exercise), solution_steps=[exercise.solution],
        points=1 if p0 else 2,
        scoring_rubric=[ScoringCriterion(criterion="Poprawne zastosowanie zależności i obliczenia.", points=1)]
            + ([] if p0 else [ScoringCriterion(criterion="Poprawny wynik w wymaganej postaci i uzasadnienie.", points=1)]),
        estimated_minutes=2 if p0 else 4, assumptions=[exercise.answer_format],
        verification_spec=spec, source_kind="ORIGINAL", source_refs=[],
        template_version="curriculum-v1", validator_status="REQUIRES_REVIEW",
        validator_version=None, review_reason="NOT_YET_VALIDATED",
    )


def generate_curriculum(data: CurriculumGenerationRequest) -> CurriculumWorksheet:
    # Interleave areas so a broad selection is not dominated by one large area.
    by_area = {area: sorted([key for key in data.skill_ids if SKILLS[key][0] == area],
        key=lambda key: sha256(f"{data.seed}|{key}".encode()).digest()) for area in AREAS}
    area_order = sorted(AREAS, key=lambda area: sha256(f"{data.seed}|area|{area}".encode()).digest())
    selected: list[str] = []
    while any(by_area.values()):
        for area in area_order:
            if by_area[area]:
                selected.append(by_area[area].pop(0))
    questions: list[CurriculumQuestion] = []
    statements: set[str] = set()
    used = {skill: 0 for skill in selected}
    exhausted: set[str] = set()
    cursor = 0
    while len(questions) < data.count:
        available = [skill for skill in selected if skill not in exhausted
                     and used[skill] < FAMILY_LIMITS.get(skill, 30)]
        if not available:
            raise ValueError("Wybrane tematy nie mają tylu różnych wariantów. Zmniejsz liczbę zadań lub dodaj tematy.")
        skill = selected[cursor % len(selected)]
        cursor += 1
        if skill not in available:
            continue
        index = len(questions)
        for attempt in range(500):
            seed = int.from_bytes(sha256(f"curriculum-v1|{data.seed}|{index}|{skill}|{attempt}".encode()).digest()[:8]) % 1000000000
            question = make_catalogue_question(skill, seed, data.difficulty, index + 1)
            if question.statement not in statements:
                break
        else:
            exhausted.add(skill)
            continue
        questions.append(question)
        statements.add(question.statement)
        used[skill] += 1
    title = (SKILLS[selected[0]][1] if len(selected) == 1 else "Matematyka — zestaw mieszany") + " — karta pracy"
    return CurriculumWorksheet(schema_version="worksheet-v2", template_version="curriculum-v1",
        provider="curriculum", status="REQUIRES_REVIEW", title=title[:150], parameters=data,
        total_points=sum(q.points for q in questions), estimated_minutes=sum(q.estimated_minutes for q in questions),
        questions=questions)