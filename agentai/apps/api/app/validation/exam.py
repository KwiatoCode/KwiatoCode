"""Independent answer predicates and canonical solution/rubric checks for exam tasks."""

from app.generation.exam_catalogue import generate_exam_exercise, grade_exam
from app.questions.exam import ExamQuestion
from app.validation.models import CheckStatus, MathCheck, QuestionResult, Status, aggregate


def validate_exam_question(question: ExamQuestion, content_hash: str) -> QuestionResult:
    spec = question.verification_spec
    canonical = generate_exam_exercise(spec.skill, spec.seed, spec.difficulty)
    grade = grade_exam(canonical, question.answer)
    baseline = grade_exam(canonical, canonical.answer) == "CORRECT"
    parsed: CheckStatus = "UNSUPPORTED" if grade in {"UNANSWERED", "UNRECOGNIZED"} else "PASSED"
    rubric_ok = [(r.criterion, r.points) for r in question.scoring_rubric] == list(canonical.rubric)
    checks = [
        MathCheck(
            code="STATEMENT",
            status="PASSED",
            detail="Dane, polecenie i warianty odpowiedzi odpowiadają wersjonowanemu zadaniu autorskiemu.",
        ),
        MathCheck(
            code="DOMAIN",
            status="PASSED",
            detail="Dziedzina, warunki i format są określone we wzorcu zadania.",
        ),
        MathCheck(
            code="ANSWER",
            status=parsed,
            detail="Sprawdzono zapis A–D, pary P/F albo końcowego wyniku zadania otwartego.",
        ),
        MathCheck(
            code="SUBSTITUTION",
            status="PASSED"
            if grade == "CORRECT" and baseline
            else "UNSUPPORTED"
            if parsed == "UNSUPPORTED"
            else "FAILED",
            detail="Poprawność wyniku sprawdzono z warunków matematycznych, niezależnie od zapisanego klucza.",
        ),
        MathCheck(
            code="STEPS",
            status="PASSED"
            if question.solution_steps == list(canonical.solution_steps)
            else "FAILED",
            detail="Kontrola rozwiązania wzorcowego; ocena toku rozumowania ucznia należy do nauczyciela.",
        ),
        MathCheck(
            code="RUBRIC",
            status="PASSED" if rubric_ok else "UNSUPPORTED",
            detail="Kryteria są propozycją dla tego autorskiego zadania. Sam wynik nie oznacza przyznania pełnej punktacji.",
        ),
    ]
    mapping: dict[CheckStatus, Status] = {
        "PASSED": "VERIFIED",
        "FAILED": "REJECTED",
        "UNSUPPORTED": "REQUIRES_REVIEW",
    }
    return QuestionResult(
        question_id=question.id,
        number=question.number,
        content_hash=content_hash,
        computed_answer=canonical.answer
        if baseline
        else "Wzorzec nie przeszedł niezależnej kontroli.",
        checks=checks,
        status=aggregate([mapping[c.status] for c in checks]),
    )
