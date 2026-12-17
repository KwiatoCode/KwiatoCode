from fractions import Fraction
from app.validation.parsing import INT, RATIONAL, UnsupportedNotation, groups, rational


def steps_correct(steps: list[str], a: int, b: int, c: int, root: Fraction) -> bool:
    """Check every instruction, operand, intermediate equality and division."""
    if len(steps) != (2 if a == 1 else 4):
        raise UnsupportedNotation("Unexpected step count")
    op, amount = groups(r"(Od obu stron odejmij|Do obu stron dodaj) ([0-9]{1,6})\.", steps[0])
    delta = -int(amount) if op == "Od obu stron odejmij" else int(amount)
    coef, first, sign, second, result = groups(
        rf"({INT})?x = ({INT}) ([+-]) ([0-9]{{1,6}}) = ({INT})", steps[1])
    term = int(second) * (1 if sign == "+" else -1)
    valid = (delta == -b and int(coef or "1") == a and int(first) == c
             and term == delta and int(result) == int(first) + term)
    if not valid:
        return False
    if a == 1:
        return Fraction(int(result)) == root
    divisor = int(groups(rf"Podziel obie strony przez ({INT})\.", steps[2])[0])
    if divisor != a:
        return False
    numerator, denominator, final = groups(rf"x = \(({INT})\) : \(({INT})\) = ({RATIONAL})", steps[3])
    if divisor == 0 or int(denominator) == 0:
        return False
    return (valid and divisor == a and int(numerator) == int(result)
            and int(denominator) == divisor
            and Fraction(int(numerator), int(denominator)) == rational(final) == root)
