"""Real HTTP -> proxy -> API -> database; cleanup only our random test UUID."""
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.engine import get_engine
from app.db.models import StudentProfile
from app.local_access import local_owner_id
from tools.student_http import call, check


def main() -> None:
    request_id = uuid4()
    owner = local_owner_id()
    pseudonym = f"TEST-E5-Łą-{request_id}"
    body: dict[str, object] = {"request_id": str(request_id), "pseudonym": pseudonym,
        "exam_year": 2027, "target_percent": 60, "lessons_per_week": 1,
        "study_minutes_per_week": 120}
    try:
        code, created = call("/api/students", body)
        check(code == 201 and isinstance(created, dict), "Create through web failed")
        code, repeated = call("/api/students", body)
        check(code == 200 and repeated == created, "Idempotent retry failed")
        code, page = call("/api/students?offset=0&limit=50")
        check(code == 200 and isinstance(page, dict), "List through web failed")
        if not isinstance(page, dict):
            raise RuntimeError("List is not an object")
        check(any(item.get("id") == str(request_id) for item in page["items"]), "Student missing from list")
        check(all("owner_id" not in item for item in page["items"]), "Owner data exposed")
        with Session(get_engine()) as session:
            row = session.get(StudentProfile, request_id)
            check(row is not None and row.owner_id == owner and row.pseudonym == pseudonym, "Commit not visible")
            count = session.scalar(select(func.count()).select_from(StudentProfile).where(StudentProfile.id == request_id))
            check(count == 1, "Retry created a duplicate")
        check(call("/api/students", {**body, "request_id": str(uuid4()), "target_percent": 101})[0] == 422, "Validation failed")
        check(call("/api/students", body, {"Origin": "https://untrusted.example"})[0] == 403, "CSRF protection failed")
        check(call("/students", headers={"Host": "127.0.0.1:8000"}, base="http://127.0.0.1:8000")[0] == 403, "Direct API exposed")
        print("UCZNIOWIE HTTP OK: zapis, lista, polskie znaki, trwalosc, ponowienie, 422 i 403.")
    finally:
        cleanup(request_id, owner, pseudonym)


def cleanup(request_id: UUID, owner: UUID, pseudonym: str) -> None:
    with Session(get_engine()) as session:
        row = session.get(StudentProfile, request_id)
        if row is not None:
            check(row.owner_id == owner and row.pseudonym == pseudonym, "Refusing to delete unrelated data")
            session.delete(row)
            session.commit()
    with Session(get_engine()) as session:
        check(session.get(StudentProfile, request_id) is None, "Test row cleanup failed")
    print("SPRZATANIE OK: usunieto tylko wlasny profil TEST-E5; bez kasowania pozostalych danych.")


if __name__ == "__main__":
    main()
