"""Only a small bounded grammar, never eval/exec or symbolic string evaluation."""
import re
from fractions import Fraction

INT = r"-?[0-9]{1,6}"
RATIONAL = rf"{INT}(?:/{INT})?"


class UnsupportedNotation(ValueError):
    pass


def normal(text: str) -> str:
    return text.replace("−", "-")


def groups(pattern: str, text: str) -> tuple[str, ...]:
    match = re.fullmatch(pattern, normal(text))
    if match is None:
        raise UnsupportedNotation("Outside the supported template notation")
    return match.groups()


def rational(text: str) -> Fraction:
    groups(rf"({RATIONAL})", text)
    parts = normal(text).split("/")
    return Fraction(int(parts[0]), int(parts[1]) if len(parts) == 2 else 1)


def coefficients(statement: str) -> tuple[int, int, int]:
    a, sign, b, c = groups(rf"Rozwiąż równanie: ({INT})?x ([+-]) ([0-9]{{1,6}}) = ({INT})\.", statement)
    return int(a or "1"), int(b) * (1 if sign == "+" else -1), int(c)


def supplied_answer(text: str) -> Fraction:
    return rational(groups(rf"x = ({RATIONAL})", text)[0])


def answer_text(value: Fraction) -> str:
    return f"x = {value}".replace("-", "−")
