from fractions import Fraction
from collections.abc import Sequence
from typing import cast
from app.generation.catalogue import answer_for, generate_exercise, grade as grade_catalogue
from app.questions.curriculum import CurriculumQuestion
from app.questions.models import Question
from app.questions.exam import ExamQuestion
from app.generation.exam_catalogue import generate_exam_exercise, grade_exam
from app.assessments.answers import numeric_answer
from app.assessments.inputs import StudentAnswer
from app.assessments.models import AnswerReport, Grade, GradedAnswer, SkillResult
from app.generation.schemas import Worksheet

def assess(worksheet: Worksheet, answers: list[StudentAnswer]) -> AnswerReport:
    questions: Sequence[Question | CurriculumQuestion | ExamQuestion] = worksheet.questions
    if [q.id for q in questions] != [a.question_id for a in answers]:
        raise ValueError('Odpowiedzi muszą odpowiadać wszystkim zadaniom w tej samej kolejności.')
    items: list[GradedAnswer] = []
    for question, response in zip(questions, answers, strict=True):
        if isinstance(question, ExamQuestion):
            exam_spec = question.verification_spec
            exam = generate_exam_exercise(exam_spec.skill, exam_spec.seed, exam_spec.difficulty)
            items.append(GradedAnswer(**response.model_dump(), number=question.number, statement=question.statement,
                expected_answer=exam.answer, skill_id=question.skill_ids[0], grade=grade_exam(exam, response.answer)))
            continue
        if isinstance(question, CurriculumQuestion):
            spec = question.verification_spec
            exercise = generate_exercise(spec.skill, spec.seed, spec.difficulty)
            result = cast(Grade, grade_catalogue(exercise, response.answer))
            items.append(GradedAnswer(**response.model_dump(), number=question.number, statement=question.statement,
                expected_answer=answer_for(exercise), skill_id=question.skill_ids[0], grade=result))
            continue
        linear_spec = question.verification_spec
        expected = Fraction(linear_spec.c - linear_spec.b, linear_spec.a)
        value = numeric_answer(response.answer)
        grade: Grade = 'UNANSWERED' if not response.answer else 'UNRECOGNIZED'
        if value is not None:
            grade = 'CORRECT' if value == expected else 'INCORRECT'
        items.append(GradedAnswer(**response.model_dump(), number=question.number, statement=question.statement, expected_answer=f'x = {expected}', skill_id=question.skill_ids[0], grade=grade))
    skills: list[SkillResult] = []
    for skill in sorted({item.skill_id for item in items}):
        group = [item for item in items if item.skill_id == skill]
        skills.append(SkillResult(skill_id=skill, total=len(group), correct=sum((item.grade == 'CORRECT' for item in group)), incorrect=sum((item.grade == 'INCORRECT' for item in group)), unanswered=sum((item.grade == 'UNANSWERED' for item in group)), unrecognized=sum((item.grade == 'UNRECOGNIZED' for item in group)), independent_correct=sum((item.grade == 'CORRECT' and item.assistance == 'INDEPENDENT' for item in group))))
    return AnswerReport(evaluator_version='linear-answers-v1' if worksheet.schema_version == 'worksheet-v1' else 'curriculum-answers-v1' if worksheet.schema_version == 'worksheet-v2' else 'exam-answers-v1', items=items, skills=skills)
