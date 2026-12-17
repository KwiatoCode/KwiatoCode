from fractions import Fraction
from app.ai_live.models import Equation, TrialResult

def check_equation(item: Equation, difficulty: str) -> TrialResult:
    if item.a == 0 or item.b == 0 or (difficulty == 'P0') != (item.a == 1) or (difficulty == 'P1' and abs(item.a) < 2):
        raise ValueError('Equation outside supported trial scope')
    answer = Fraction(item.c - item.b, item.a)
    given = Fraction(item.answer_numerator, item.answer_denominator)
    correct = answer == given and item.a * given + item.b == item.c
    return TrialResult(statement=f"{item.a}x {('+' if item.b > 0 else '−')} {abs(item.b)} = {item.c}", model_answer=f'x = {given}', calculated_answer=f'x = {answer}', math_status='VERIFIED' if correct else 'REJECTED', checks=['Współczynniki i poziom: OK', 'Dziedzina: liczby rzeczywiste; a ≠ 0', 'Dokładny wynik i podstawienie: ' + ('OK' if correct else 'BŁĄD')])
