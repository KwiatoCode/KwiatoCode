"""Real web/API/DB round trip; removes only its own synthetic record."""
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import GeneratedArtifact
from app.local_access import local_owner_id
from app.materials.schemas import MaterialRead
from tools.student_http import call, check


def main() -> None:
    ident = uuid4()
    title = f"TEST-E9A-Łą-{ident}"
    owner = local_owner_id()
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Missing generator preview")
        body = {"request_id": str(ident), "title": title, "worksheet": worksheet}
        code, saved = call("/api/materials", body)
        check(code == 201, "Saving material failed")
        result = MaterialRead.model_validate(saved)
        check(result.status == "DRAFT" and result.content.report.approval_status == "UNAPPROVED", "False approval")
        check(result.validation_status == "VERIFIED", "Missing validation")
        code, repeated = call("/api/materials", body)
        check(code == 200 and repeated == saved, "Duplicate on retry")
        code, reopened = call(f"/api/materials/{ident}")
        check(code == 200 and reopened == saved, "Cannot reopen saved material")
        code, page = call("/api/materials")
        check(code == 200 and isinstance(page, dict), "Library unavailable")
        if isinstance(page, dict):
            check(any(item.get("id") == str(ident) for item in page["items"]), "Missing library item")
            check(all("content" not in item and "owner_id" not in item for item in page["items"]), "Private data leaked")
        with Session(get_engine()) as session:
            row = session.get(GeneratedArtifact, ident)
            check(row is not None and row.owner_id == owner and row.title == title, "Commit not visible")
            if row is not None:
                check(row.content == result.content.model_dump(mode="json"), "Database content mismatch")
        check(call("/api/materials", {**body, "title": "Changed title"})[0] == 409, "Conflict not detected")
        check(call("/api/materials", {**body, "status": "READY"})[0] == 422, "Injected approval accepted")
        check(call("/api/materials", body, {"Origin": "https://untrusted.example"})[0] == 403, "Foreign origin accepted")
        check(call("/materials", base="http://127.0.0.1:8000", headers={"Host": "127.0.0.1:8000"})[0] == 403, "Direct API exposed")
        print("MATERIALY HTTP OK: zapis, ponowny odczyt, lista, raport, 409/422/403 i brak duplikatu.")
    finally:
        cleanup(ident, owner, title)


def cleanup(ident: UUID, owner: UUID, title: str) -> None:
    with Session(get_engine()) as session:
        row = session.get(GeneratedArtifact, ident)
        if row is not None:
            check(row.owner_id == owner and row.title == title, "Refusing to remove unrelated data")
            session.delete(row)
            session.commit()
    print("SPRZATANIE E9A OK: tylko wlasny material testowy; pozostale dane nienaruszone.")


if __name__ == "__main__":
    main()
