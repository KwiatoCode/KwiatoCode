from collections.abc import Callable
from fractions import Fraction
from app.questions.models import Question
from app.validation.models import CheckCode, MathCheck
from app.validation.parsing import UnsupportedNotation, supplied_answer
from app.validation.steps import steps_correct


def check(code: CheckCode, operation: Callable[[], bool], detail: str) -> MathCheck:
    try:
        status = "PASSED" if operation() else "FAILED"
    except UnsupportedNotation:
        return MathCheck(code=code, status="UNSUPPORTED", detail="Zapis poza zakresem walidatora — potrzebny przegląd.")
    except ZeroDivisionError:
        return MathCheck(code=code, status="FAILED", detail="Wykryto dzielenie przez zero.")
    if status == "PASSED":
        return MathCheck(code=code, status="PASSED", detail=detail)
    return MathCheck(code=code, status="FAILED", detail="Wykryto niezgodność w tym sprawdzeniu.")


def rubric_supported(question: Question, a: int) -> bool:
    expected = [("Poprawne przekształcenie równania.", 1)]
    if a != 1:
        expected.append(("Poprawne wyznaczenie x.", 1))
    if [(r.criterion, r.points) for r in question.scoring_rubric] != expected:
        raise UnsupportedNotation("Rubric needs human review")
    return True


def run_checks(q: Question, a: int, b: int, c: int, root: Fraction) -> list[MathCheck]:
    spec = q.verification_spec
    return [
        check("STATEMENT", lambda: (a, b, c) == (spec.a, spec.b, spec.c), "Odczytano równanie z treści; współczynniki są spójne."),
        check("DOMAIN", lambda: a != 0 and spec.domain == "REAL" and q.assumptions == ["x ∈ ℝ"], "Dziedzina rzeczywista; niezerowy współczynnik daje jedno rozwiązanie."),
        check("ANSWER", lambda: supplied_answer(q.answer) == root, "Niezależne rozwiązanie zgadza się z odpowiedzią."),
        check("SUBSTITUTION", lambda: a * supplied_answer(q.answer) + b == c, "Podstawienie odpowiedzi daje dokładną równość obu stron."),
        check("STEPS", lambda: steps_correct(q.solution_steps, a, b, c, root), "Działania, znaki i wszystkie równości w krokach są poprawne."),
        check("RUBRIC", lambda: rubric_supported(q, a), "Kryteria i suma punktów odpowiadają szablonowi (nie ocenie CKE)."),
    ]
