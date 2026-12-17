"""Independent solver. Does not call generation.linear or reuse its solution."""
import hashlib
import json
from fractions import Fraction
from pydantic import BaseModel
from app.generation.schemas import Worksheet, parse_worksheet
from app.questions.curriculum import CurriculumQuestion
from app.questions.exam import ExamQuestion
from app.validation.exam import validate_exam_question
from app.validation.curriculum import validate_catalogue_question
from app.questions.models import Question
from app.validation.checks import run_checks
from app.validation.models import CheckStatus, QuestionResult, Status, aggregate
from app.validation.parsing import answer_text, coefficients
from app.validation.report import MathReport


def fingerprint(model: BaseModel) -> str:
    raw = json.dumps(model.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_question(candidate: Question | CurriculumQuestion | ExamQuestion) -> QuestionResult:
    # Revalidate copies too; callers cannot bypass schema using model_copy.
    if isinstance(candidate, ExamQuestion):
        exam_question = ExamQuestion.model_validate(candidate.model_dump())
        return validate_exam_question(exam_question, fingerprint(exam_question))
    if isinstance(candidate, CurriculumQuestion):
        catalogue_question = CurriculumQuestion.model_validate(candidate.model_dump())
        return validate_catalogue_question(catalogue_question, fingerprint(catalogue_question))
    question = Question.model_validate(candidate.model_dump())
    a, b, c = coefficients(question.statement)
    root = Fraction(c - b, a)
    checks = run_checks(question, a, b, c, root)
    mapping: dict[CheckStatus, Status] = {"PASSED": "VERIFIED", "FAILED": "REJECTED", "UNSUPPORTED": "REQUIRES_REVIEW"}
    return QuestionResult(
        question_id=question.id, number=question.number, content_hash=fingerprint(question),
        computed_answer=answer_text(root), checks=checks,
        status=aggregate([mapping[c.status] for c in checks]),
    )


def validate_worksheet(candidate: Worksheet) -> MathReport:
    worksheet = parse_worksheet(candidate.model_dump())
    results = [validate_question(q) for q in worksheet.questions]
    return MathReport(
        schema_version="math-report-v1", validator_version="linear-check-v1" if worksheet.schema_version == "worksheet-v1" else "curriculum-check-v1" if worksheet.schema_version == "worksheet-v2" else "exam-check-v1",
        worksheet_hash=fingerprint(worksheet), status=aggregate([q.status for q in results]),
        approval_status="UNAPPROVED", results=results,
    )
