"""Real HTTP checks through Next.js and FastAPI; no writes or paid calls."""
import argparse
import re
from fractions import Fraction

from app.generation.schemas import MockWorksheet
from tools.student_http import call, check


def verify_math(sheet: MockWorksheet) -> None:
    # This probe is NOT a general-purpose production validator.
    for question in sheet.questions:
        statement = question.statement.replace("−", "-")
        match = re.fullmatch(r"Rozwiąż równanie: (-?\d*)x ([+-]) (\d+) = (-?\d+)\.", statement)
        check(match is not None, "Statement does not match the linear template")
        assert match is not None
        a, sign, b, c = match.groups()
        result = Fraction(int(c) - int(b) * (1 if sign == "+" else -1), int(a or "1"))
        answer = int(question.answer.split(" = ")[1].replace("−", "-"))
        check(result == answer, "Wrong answer in template output")
        check(question.validator_status == "REQUIRES_REVIEW", "False verification status")


def run(web_base: str, api_base: str) -> None:
    data = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
            "count": 5, "duration_minutes": 15, "seed": 2027}
    path = "/api/generation/preview"
    status, body = call(path, data, base=web_base)
    check(status == 200, "Next.js did not return a generated preview")
    sheet = MockWorksheet.model_validate(body)
    check(sheet.parameters.model_dump() == data, "Wrong echoed parameters")
    check(len(sheet.questions) == 5 and sheet.total_points == 10, "Wrong count or points")
    check(sheet.provider == "mock" and sheet.status == "REQUIRES_REVIEW", "Wrong provider/status")
    verify_math(sheet)
    retry_status, retry = call(path, data, base=web_base)
    check(retry_status == 200 and retry == body, "Same inputs did not replay exactly")
    changed_status, changed = call(path, {**data, "seed": 2028}, base=web_base)
    check(changed_status == 200, "Second seed failed")
    check(MockWorksheet.model_validate(changed).questions != sheet.questions, "Seed ignored")
    p0_status, p0 = call(path, {**data, "difficulty": "P0", "count": 10}, base=web_base)
    check(p0_status == 200, "P0 failed")
    verify_math(MockWorksheet.model_validate(p0))
    check(call(path, {**data, "count": 11}, base=web_base)[0] == 422, "Count limit ignored")
    check(call(path, {**data, "difficulty": "P4"}, base=web_base)[0] == 422, "Unsupported level accepted")
    check(call(path, data, {"Origin": "https://evil.example"}, web_base)[0] == 403, "Origin gate failed")
    check(call("/generation/preview", data, {"Host": "127.0.0.1:8000"}, api_base)[0] == 403,
          "Direct API without internal token accepted")
    print("GENERATOR HTTP OK: panel -> API, P0/P1, seed, zadania i odpowiedzi.")
    print("GENERATOR GRANICE OK: 422 / 403; wszystkie zadania REQUIRES_REVIEW.")
    print("PODGLAD: bez zapisu w bazie, bez AI, bez eksportu i bez zatwierdzania.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--web-base", default="http://web:3000")
    parser.add_argument("--api-base", default="http://api:8000")
    args = parser.parse_args()
    run(args.web_base, args.api_base)
