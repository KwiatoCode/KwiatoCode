"""Generuje prosty kontrakt TS z modelu odpowiedzi FastAPI, bez dodatkowego SDK."""
import json
import sys
from pathlib import Path

from app.schemas import HealthResponse


def render() -> str:
    schema = HealthResponse.model_json_schema()
    value = json.dumps(schema["properties"]["status"]["const"])
    return (
        "// Generated from the API schema. Run: python -m tools.contract\n"
        f"export type HealthResponse = {{ status: {value} }};\n"
    )


def main() -> None:
    target = Path(__file__).resolve().parents[2] / "web/src/lib/health-contract.ts"
    if "--check" in sys.argv:
        if not target.exists() or target.read_text(encoding="utf-8") != render():
            raise SystemExit("BLAD: kontrakt API i TypeScript roznia sie.")
        print("Kontrakt API -> TypeScript: OK")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
