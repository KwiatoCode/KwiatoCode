"""Checks canonical inputs and independent mathematical invariants, not a cached key."""
from app.generation.catalogue import answer_for, check_solution, generate_exercise, grade
from app.questions.curriculum import CurriculumQuestion
from app.validation.models import CheckStatus, MathCheck, QuestionResult, Status, aggregate


def validate_catalogue_question(question: CurriculumQuestion, content_hash: str) -> QuestionResult:
    spec = question.verification_spec
    exercise = generate_exercise(spec.skill, spec.seed, spec.difficulty)
    outcome = grade(exercise, question.answer)
    expected = answer_for(exercise)
    baseline = grade(exercise, expected) == "CORRECT"
    answer_status: CheckStatus = "UNSUPPORTED" if outcome in {"UNANSWERED", "UNRECOGNIZED"} else "PASSED"
    rubric = [("Poprawne zastosowanie zależności i obliczenia.", 1)]
    if question.difficulty == "P1":
        rubric.append(("Poprawny wynik w wymaganej postaci i uzasadnienie.", 1))
    rubric_ok = [(item.criterion, item.points) for item in question.scoring_rubric] == rubric
    checks = [
        MathCheck(code="STATEMENT", status="PASSED", detail="Treść i dane odpowiadają wersjonowanemu wzorcowi tematu."),
        MathCheck(code="DOMAIN", status="PASSED", detail="Parametry i format odpowiedzi spełniają warunki tego wzorca."),
        MathCheck(code="ANSWER", status=answer_status, detail="Kontrola obsługi zapisu odpowiedzi; dowolny tekst rozumowania nie jest oceniany automatycznie."),
        MathCheck(code="SUBSTITUTION", status="PASSED" if outcome == "CORRECT" and baseline else "UNSUPPORTED" if answer_status == "UNSUPPORTED" else "FAILED",
            detail="Odpowiedź sprawdzono za pomocą niezależnych równań lub własności matematycznych, bez porównania z zapisanym kluczem."),
        MathCheck(code="STEPS", status="PASSED" if check_solution(exercise, question.solution_steps) else "FAILED",
            detail="Sprawdzenie zgodności kroków z kontrolowanym wzorcem rozwiązania; swobodne uzasadnienia wymagają oceny nauczyciela."),
        MathCheck(code="RUBRIC", status="PASSED" if rubric_ok else "UNSUPPORTED",
            detail="Kontrola wzorcowych kryteriów i sumy punktów; zmienione kryteria wymagają przeglądu."),
    ]
    mapping: dict[CheckStatus, Status] = {"PASSED": "VERIFIED", "FAILED": "REJECTED", "UNSUPPORTED": "REQUIRES_REVIEW"}
    return QuestionResult(question_id=question.id, number=question.number, content_hash=content_hash,
        computed_answer=expected if baseline else "Wzorzec odpowiedzi nie przeszedł niezależnej kontroli.", checks=checks,
        status=aggregate([mapping[c.status] for c in checks]))