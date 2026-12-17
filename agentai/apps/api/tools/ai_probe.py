"""Test only local configuration and template generation. No provider HTTP calls."""
from app.ai.config import current_status
from app.ai.models import AIStatus
from app.generation.schemas import GenerationRequest, MockWorksheet
from app.generation.service import generate_preview
from tools.student_http import call, check


def main() -> None:
    code, data = call("/api/ai/status")
    check(code == 200, "Cannot read AI configuration through web/API")
    status = AIStatus.model_validate(data)
    check(status == current_status(), "Configuration differs between API and proxy")
    check(status.active_provider == "mock" and status.remote_calls_enabled is False,
          "False claim of an active remote model")
    check(call("/api/ai/status?key=forbidden")[0] == 400, "Query was accepted")
    check(call("/api/ai/status", headers={"Origin": "https://untrusted.example"})[0] == 403,
          "Foreign origin was accepted")
    check(call("/ai/status", base="http://127.0.0.1:8000",
               headers={"Host": "127.0.0.1:8000"})[0] == 403, "API token is not required")
    params = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
              "count": 5, "duration_minutes": 15, "seed": 2027}
    code, data = call("/api/generation/preview", params)
    check(code == 200, "Template provider unavailable")
    check(MockWorksheet.model_validate(data) == generate_preview(GenerationRequest(**params)),
          "Template changed through provider adapter")
    print("AI CONFIG HTTP OK: rzeczywisty odczyt pliku; tylko mock, bez polaczenia z modelem.")
    print("AI GRANICE OK: 400/403; adapter zwraca niezmieniony szkic, bez zapisu i wydatkow.")


if __name__ == "__main__":
    main()
