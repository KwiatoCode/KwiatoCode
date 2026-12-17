"""Re-read only a completed, independently correct recorded trial."""
import re
from uuid import NAMESPACE_URL, UUID, uuid5
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation, TrialResult
from app.db.models.ai_call import AICall


def material_id(owner: UUID, call_id: UUID) -> UUID:
    return uuid5(NAMESPACE_URL, f"agentai:ai-import-v1:{owner}:{call_id}")


def verified_equation(row: AICall) -> Equation:
    if row.state != "COMPLETE" or row.error_code is not None or row.result is None:
        raise ValueError("Trial is not complete")
    result = TrialResult.model_validate(row.result)
    if result.math_status != "VERIFIED" or row.difficulty not in ("P0", "P1"):
        raise ValueError("Trial is not verified")
    # The old ledger keeps canonical display fields, not raw coefficients.
    # Parse a bounded exact grammar and compare the ENTIRE re-computed result.
    equation = re.fullmatch(r"(-?[1-9])x ([+−]) ([1-9]) = (-?[0-9]{1,2})", result.statement)
    answer = re.fullmatch(r"x = (-?[0-9]{1,5})(?:/([1-9][0-9]{0,4}))?", result.model_answer)
    if equation is None or answer is None:
        raise ValueError("Unsupported recorded format")
    a, sign, b, c = equation.groups()
    numerator, denominator = answer.groups()
    item = Equation(a=int(a), b=int(b) * (1 if sign == "+" else -1), c=int(c),
                    answer_numerator=int(numerator), answer_denominator=int(denominator or "1"))
    if check_equation(item, row.difficulty).model_dump() != result.model_dump():
        raise ValueError("Recorded result disagrees with independent arithmetic")
    return item
