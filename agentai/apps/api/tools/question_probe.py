"""Real HTTP contract test. No writes, imports or validation status changes."""
import argparse
from app.generation.schemas import MockWorksheet
from app.questions.models import Question
from tools.student_http import call, check


def run(web_base: str) -> None:
    data = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
            "count": 5, "duration_minutes": 15, "seed": 2027}
    path = "/api/generation/preview"
    status, body = call(path, data, base=web_base)
    check(status == 200, "Question contract HTTP failed")
    sheet = MockWorksheet.model_validate(body)
    check(sheet.schema_version == "worksheet-v1", "Wrong envelope version")
    check(sheet.questions[0].id == "60c67ff3-e84c-5d5d-9198-6657a244b580", "Unstable question ID")
    for q in sheet.questions:
        Question.model_validate_json(q.model_dump_json())
        check(q.validator_status == "REQUIRES_REVIEW" and q.validator_version is None,
              "Structure incorrectly promoted to mathematical verification")
    status, fewer = call(path, {**data, "count": 3, "duration_minutes": 20}, base=web_base)
    check(status == 200, "Smaller preview failed")
    check(MockWorksheet.model_validate(fewer).questions == sheet.questions[:3], "Question identity changed")
    check(call(path, {**data, "schema_version": "forged"}, base=web_base)[0] == 422,
          "Client-supplied schema/version override was accepted")
    print("QUESTION HTTP OK: question-v1, pola, ID, punktacja i dane rownania.")
    print("STATUS OK: sprawdzenie struktury nie nadaje VERIFIED; nadal REQUIRES_REVIEW.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--web-base", default="http://web:3000")
    run(parser.parse_args().web_base)
