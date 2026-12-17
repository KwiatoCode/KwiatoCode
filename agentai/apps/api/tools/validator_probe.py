"""Live proxy checks, including deliberate errors in an unsaved synthetic draft."""
import argparse
import copy
from app.generation.schemas import MockWorksheet
from app.validation.report import MathReport
from app.validation.service import fingerprint
from tools.student_http import call, check


def run(web_base: str, api_base: str) -> None:
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    status, data = call("/api/generation/preview", parameters, base=web_base)
    check(status == 200, "Preview unavailable")
    sheet = MockWorksheet.model_validate(data)
    body = {"worksheet": sheet.model_dump(mode="json")}
    path = "/api/generation/validate"
    status, value = call(path, body, base=web_base)
    check(status == 200, "Validation HTTP failed")
    report = MathReport.model_validate(value)
    check(report.status == "VERIFIED" and report.approval_status == "UNAPPROVED", "Wrong validation/approval")
    check(report.worksheet_hash == fingerprint(sheet), "Stale worksheet report")
    for q, result in zip(sheet.questions, report.results, strict=True):
        check(result.content_hash == fingerprint(q), "Wrong question content hash")
    check(call(path, body, base=web_base) == (status, value), "Validation is not deterministic")
    wrong = copy.deepcopy(body)
    wrong["worksheet"]["questions"][0]["answer"] = "x = 999"
    code, error_report = call(path, wrong, base=web_base)
    check(code == 200 and MathReport.model_validate(error_report).status == "REJECTED", "Wrong answer not rejected")
    wrong = copy.deepcopy(body)
    wrong["worksheet"]["questions"][0]["solution_steps"][1] = "3x = 33 − 3 = 31"
    code, error_report = call(path, wrong, base=web_base)
    check(code == 200 and MathReport.model_validate(error_report).status == "REJECTED", "Wrong step not rejected")
    wrong["worksheet"]["questions"][0]["solution_steps"] = ["Inna metoda."]
    code, unknown_report = call(path, wrong, base=web_base)
    check(code == 200 and MathReport.model_validate(unknown_report).status == "REQUIRES_REVIEW", "Unknown notation accepted")
    wrong["worksheet"]["questions"][0]["validator_status"] = "VERIFIED"
    check(call(path, wrong, base=web_base)[0] == 422, "Forged input status accepted")
    check(call(path, body, {"Origin": "https://evil.example"}, web_base)[0] == 403, "Origin gate failed")
    check(call("/generation/validate", body, {"Host": "127.0.0.1:8000"}, api_base)[0] == 403, "Missing API token accepted")
    print("WALIDATOR HTTP OK: 5/5 VERIFIED; decyzja korepetytora nadal UNAPPROVED.")
    print("WALIDATOR GRANICE OK: zla odpowiedz i bledny krok -> REJECTED; inny zapis -> REQUIRES_REVIEW.")
    print("WALIDATOR DANE OK: SHA256 tresci, deterministycznosc, 422/403; bez zapisu i AI.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--web-base", default="http://web:3000")
    parser.add_argument("--api-base", default="http://api:8000")
    args = parser.parse_args()
    run(args.web_base, args.api_base)
