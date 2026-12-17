"""Canonical presentation/identity of input data. Does not solve the equation."""
from uuid import NAMESPACE_URL, uuid5
from app.questions.specification import LinearEquationSpec


def question_id(spec: LinearEquationSpec) -> str:
    key = f"agentai:linear-v1:{spec.a}:{spec.b}:{spec.c}"
    return str(uuid5(NAMESPACE_URL, key))


def statement_for(spec: LinearEquationSpec) -> str:
    coefficient = "x" if spec.a == 1 else f"{spec.a}x".replace("-", "−")
    sign = "+" if spec.b > 0 else "−"
    rhs = str(spec.c).replace("-", "−")
    return f"Rozwiąż równanie: {coefficient} {sign} {abs(spec.b)} = {rhs}."
