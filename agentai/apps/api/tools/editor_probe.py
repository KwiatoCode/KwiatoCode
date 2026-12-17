"""Integration on the real web/API/DB: only unique synthetic materials are removed."""
from copy import deepcopy
from uuid import uuid4
from app.materials.schemas import MaterialRead
from app.local_access import local_owner_id
from tools.material_probe import cleanup
from tools.student_http import call, check


def main() -> None:
    ids, owner = [uuid4() for _ in range(3)], local_owner_id()
    titles = [f"TEST-E9B-Łą-{ident}" for ident in ids]
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Preview unavailable")
        body = {"request_id": str(ids[0]), "title": titles[0], "worksheet": worksheet}
        code, original = call("/api/materials", body)
        check(code == 201, "Cannot save original")
        bad = deepcopy(body)
        bad.update(request_id=str(ids[1]), title=titles[1])
        bad["worksheet"]["questions"][0]["answer"] = "x = 999"
        code, rejected = call("/api/materials", bad)
        check(code == 201 and MaterialRead.model_validate(rejected).validation_status == "REJECTED", "False verification")
        edited = deepcopy(body)
        edited.update(request_id=str(ids[2]), title=titles[2])
        code, batch = call("/api/generation/preview", {**parameters, "count": 10, "seed": 2028})
        check(code == 200 and isinstance(batch, dict), "Replacement unavailable")
        w = edited["worksheet"]
        used = {q["id"] for q in w["questions"]}
        w["questions"][-1] = next(q for q in batch["questions"] if q["id"] not in used)
        del w["questions"][1]
        for n, question in enumerate(w["questions"], 1):
            question["number"] = n
        w["parameters"]["count"] = len(w["questions"])
        w["total_points"] = sum(q["points"] for q in w["questions"])
        w["estimated_minutes"] = sum(q["estimated_minutes"] for q in w["questions"])
        code, saved = call("/api/materials", edited)
        check(code == 201, "Cannot save edited copy")
        result = MaterialRead.model_validate(saved)
        check(result.validation_status == "VERIFIED" and result.question_count == 4, "Wrong copy content")
        check(result.status == "DRAFT" and result.content.report.approval_status == "UNAPPROVED", "False approval")
        check(call("/api/materials", edited) == (200, saved), "Retry created a duplicate")
        check(call(f"/api/materials/{ids[2]}") == (200, saved), "Copy not persisted")
        check(call(f"/api/materials/{ids[0]}") == (200, original), "Original was changed")
        check(call(f"/api/materials/{ids[1]}") == (200, rejected), "Rejected copy was changed")
        check(call("/api/materials", {**edited, "title": "Other title"})[0] == 409, "Missing conflict")
        print("EDYTOR HTTP OK: kopie, REJECTED/VERIFIED, wymiana, usuniecie, odczyt i ponowienie.")
        print("ORYGINAL OK: niezmieniony; kazda kopia DRAFT i UNAPPROVED.")
    finally:
        for ident, title in zip(ids, titles, strict=True):
            cleanup(ident, owner, title)


if __name__ == "__main__":
    main()
