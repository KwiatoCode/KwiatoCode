import re
from fractions import Fraction
NUMBER = '[+-]?[0-9]{1,9}(?:[.,][0-9]{1,9})?'
FRACTION = '[+-]?[0-9]{1,9}\\s*/\\s*[+-]?[0-9]{1,9}'

def numeric_answer(text: str) -> Fraction | None:
    value = text.strip().replace('−', '-')
    if len(value) > 80:
        return None
    value = re.sub('^[xX]\\s*=\\s*', '', value)
    try:
        if re.fullmatch(NUMBER, value):
            return Fraction(value.replace(',', '.'))
        if re.fullmatch(FRACTION, value):
            numerator, denominator = value.split('/')
            return Fraction(int(numerator), int(denominator))
    except (ValueError, ZeroDivisionError):
        pass
    return None
