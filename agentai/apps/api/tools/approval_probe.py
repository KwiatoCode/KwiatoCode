"""Real web/API/PostgreSQL approval, retry, concurrency and isolated cleanup."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4
from app.local_access import local_owner_id
from app.materials.approval_integrity import review_hash
from app.materials.schemas import MaterialRead
from tools.material_probe import cleanup
from tools.student_http import call, check


def confirm(material: object) -> dict[str, object]:
    return {"confirmed": True, "expected_hash": review_hash(MaterialRead.model_validate(material))}


def main() -> None:
    ids, owner = [uuid4() for _ in range(3)], local_owner_id()
    titles = [f"TEST-E9C-Łą-{ident}" for ident in ids]
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Preview unavailable")
        body = {"request_id": str(ids[0]), "title": titles[0], "worksheet": worksheet}
        code, saved = call("/api/materials", body)
        check(code == 201, "Draft save failed")
        path, payload = f"/api/materials/{ids[0]}/approve", confirm(saved)
        check(call(path, {**payload, "confirmed": False})[0] == 422, "Confirmation not required")
        check(call(path, {**payload, "status": "READY"})[0] == 422, "Injected state accepted")
        check(call(path, {**payload, "expected_hash": "0" * 64})[0] == 409, "Stale snapshot approved")
        check(call(path, payload, {"Origin": "https://untrusted.example"})[0] == 403, "Foreign origin accepted")
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda _: call(path, payload), range(2)))
        check(replies[0] == replies[1] and replies[0][0] == 200, "Concurrent decisions differ")
        ready = MaterialRead.model_validate(replies[0][1])
        check(ready.status == "READY" and ready.content.approval is not None, "Missing persisted approval")
        check(call(path, payload) == replies[0], "Retry changed decision time")
        check(call(f"/api/materials/{ids[0]}") == replies[0], "Approved material cannot be reopened")
        check(call("/api/materials", body) == replies[0], "Old save retry demoted approved material")
        # An independently saved copy never inherits the original decision.
        code, copy = call("/api/materials", {**body, "request_id": str(ids[1]), "title": titles[1]})
        check(code == 201 and MaterialRead.model_validate(copy).content.approval is None, "Copy inherited approval")
        check(call(f"/api/materials/{ids[1]}/approve", payload)[0] == 409, "Original receipt applies to copy")
        bad = deepcopy(body)
        bad.update(request_id=str(ids[2]), title=titles[2])
        bad["worksheet"]["questions"][0]["answer"] = "x = 999"
        code, rejected = call("/api/materials", bad)
        check(code == 201, "Cannot save negative test draft")
        check(call(f"/api/materials/{ids[2]}/approve", confirm(rejected))[0] == 409, "Rejected draft approved")
        code, page = call("/api/materials")
        check(code == 200 and isinstance(page, dict), "Library unreadable with approved records")
        check(any(item["id"] == str(ids[0]) and item["status"] == "READY" for item in page["items"]), "Missing READY on list")
        print("ZATWIERDZANIE HTTP OK: jawna decyzja, READY, odczyt i niezmienny czas ponowienia.")
        print("ZATWIERDZANIE GRANICE OK: dwie proby, 409/422/403; bledy blokowane, kopia niezatwierdzona.")
    finally:
        for ident, title in zip(ids, titles, strict=True):
            cleanup(ident, owner, title)


if __name__ == "__main__":
    main()
