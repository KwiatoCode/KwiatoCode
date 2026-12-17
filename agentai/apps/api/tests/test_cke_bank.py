import copy
from hashlib import sha256
import json
from uuid import uuid4, UUID
import pytest
from sqlalchemy.orm import Session
from app.cke_bank.catalog import load_release
from app.db.models import GeneratedArtifact, User
from app.auth.access import require_tutor
from app.main import app
from app.local_access import LOCAL_OWNER_ID

@pytest.fixture
def bank(tmp_path, monkeypatch):
    root = tmp_path / "bank"
    root.mkdir()
    (root / "pdf").mkdir()
    docs = []
    for kind in ["ARKUSZ", "ZASADY"]:
        pdf = ("%PDF-1.4 synthetic " + kind + " " * 100).encode()
        digest = sha256(pdf).hexdigest()
        (root / "pdf" / f"{digest}.pdf").write_bytes(pdf)
        pages = root / "pages" / digest
        pages.mkdir(parents=True)
        image = b"\xff\xd8\xff" + kind.encode() + b"x" * 150
        for n in (1, 2, 3):
            (pages / f"{n}.jpg").write_bytes(image)
        docs.append({"id": digest, "title": "Arkusz 2003" if kind == "ARKUSZ" else "TEACHER_RUBRIC_ONLY",
            "year": 2003, "session": "maj", "formula": "2002", "kind": kind,
            "source_url": "https://oke.wroc.pl/public/example.pdf",
            "landing_url": "https://oke.wroc.pl/public/", "size_bytes": len(pdf),
            "pages": [{"sha256": sha256(image).hexdigest(), "size_bytes": len(image)}] * 3,
            "warnings": []})
    tasks = [{"id": sha256(str(n).encode()).hexdigest(), "document_id": docs[0]["id"],
        "number": str(n), "page_start": 2, "page_end": 2, "points": 1,
        "topics": ["Równania i nierówności"] if n % 2 else [], "text_excerpt": "Rozwiąż x < 0.",
        "rules": [docs[1]["id"]] if n % 2 else [],
        "classification_status": "SUGGESTED" if n % 2 else "UNCLASSIFIED"} for n in range(1, 26)]
    data = {"schema_version": "cke-bank-v1", "documents": docs, "tasks": tasks,
            "topics": ["Równania i nierówności"]}
    from app.cke_bank.models import Catalog
    Catalog.model_validate_json(json.dumps(data))
    (root / "catalog.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("AGENTAI_CKE_BANK_DIR", str(root))
    yield root, data
    load_release.cache_clear()


def payload(client, bank, ids=None):
    return {"request_id": str(uuid4()), "title": "Zestaw CKE", "catalog_hash": client.get("/cke-bank/catalog").json()["catalog_hash"],
            "task_ids": ids or [bank[1]["tasks"][0]["id"]]}


def test_catalog_filters_pages_and_original_assets(student_client, bank):
    options = student_client.get("/cke-bank/catalog")
    assert options.status_code == 200 and options.json()["task_count"] == 25
    assert options.json()["without_rules_count"] == 12
    assert student_client.get("/cke-bank/tasks?year=2003").json()["total"] == 25
    assert student_client.get("/cke-bank/tasks?year=2002").json()["total"] == 0
    assert student_client.get("/cke-bank/tasks?q=rozwiaz&rules=yes").json()["total"] == 13
    assert student_client.get("/cke-bank/tasks?topic=unclassified").json()["total"] == 12
    first = student_client.get("/cke-bank/tasks").json()
    last = student_client.get("/cke-bank/tasks?offset=20").json()
    assert [len(first["items"]), len(last["items"])] == [20, 5]
    assert len({t["id"] for t in first["items"] + last["items"]}) == 25
    ident = bank[1]["tasks"][0]["id"]
    assert student_client.get(f"/cke-bank/tasks/{ident}").json()["task"]["id"] == ident
    digest = bank[1]["documents"][0]["id"]
    pdf = student_client.get(f"/cke-bank/files/{digest}")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
    assert pdf.headers["cache-control"] == "no-store"
    assert student_client.get(f"/cke-bank/pages/{digest}/2").content.startswith(b"\xff\xd8\xff")
    assert student_client.get(f"/cke-bank/pages/{digest}/4").status_code == 404


@pytest.mark.parametrize("path", ["tasks?year=1900", "tasks?year=2101", "tasks?offset=-1", "tasks?formula=BAD",
    "tasks?topic=unknown", "tasks?rules=bad", "tasks?offset=0&offset=1", "tasks?owner_id=other",
    "catalog?url=http://evil.example", "sets?offset=1&offset=2"])
def test_bad_queries_fail(student_client, bank, path):
    assert student_client.get("/cke-bank/" + path).status_code in {400, 422}


def test_auth_and_asset_integrity(student_client, bank):
    digest = bank[1]["documents"][0]["id"]
    assert student_client.get("/cke-bank/catalog", headers={"X-AgentAI-Internal": ""}).status_code == 403
    assert student_client.get(f"/cke-bank/pages/{digest}/1", headers={"X-AgentAI-Internal": ""}).status_code == 403
    image = bank[0] / "pages" / digest / "1.jpg"
    image.write_bytes(b"x" * image.stat().st_size)
    response = student_client.get(f"/cke-bank/pages/{digest}/1")
    assert response.status_code == 503 and str(bank[0]) not in response.text
    assert student_client.get("/cke-bank/files/" + "0" * 64).status_code == 404


def test_sets_persist_idempotently_and_do_not_break_materials(student_client, bank, db_engine):
    data = payload(student_client, bank)
    first = student_client.post("/cke-bank/sets", json=data)
    assert first.status_code == 201
    saved = first.json()
    assert saved["status"] == "DRAFT" and saved["math_status"] == "NOT_EVALUATED"
    assert saved["content"]["approval"] is None
    assert student_client.post("/cke-bank/sets", json=data).json() == saved
    assert student_client.post("/cke-bank/sets", json={**data, "title": "Zmiana"}).status_code == 409
    assert student_client.get("/cke-bank/sets").json()["total"] == 1
    assert student_client.get("/materials").json()["total"] == 0
    assert student_client.get("/materials/" + data["request_id"]).status_code == 404
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(data["request_id"]))
        assert row.owner_id == LOCAL_OWNER_ID and row.student_id is None
    assert student_client.get("/cke-bank/sets/" + data["request_id"]).json() == saved


def test_approval_bound_to_snapshot_and_student_edition_excludes_rules(student_client, bank):
    saved = student_client.post("/cke-bank/sets", json=payload(student_client, bank)).json()
    url = "/cke-bank/sets/" + saved["id"]
    assert student_client.get(url + "/edition/student").status_code == 409
    for data in [{"confirmed": False, "expected_hash": saved["review_hash"]},
                 {"confirmed": 1, "expected_hash": saved["review_hash"]}]:
        assert student_client.post(url + "/approve", json=data).status_code == 422
    assert student_client.post(url + "/approve", json={"confirmed": True, "expected_hash": "0" * 64}).status_code == 409
    data = {"confirmed": True, "expected_hash": saved["review_hash"]}
    approved = student_client.post(url + "/approve", json=data)
    assert approved.status_code == 200 and approved.json()["math_status"] == "NOT_EVALUATED"
    assert student_client.post(url + "/approve", json=data).json() == approved.json()
    pupil = student_client.get(url + "/edition/student")
    teacher = student_client.get(url + "/edition/teacher")
    assert pupil.status_code == teacher.status_code == 200
    assert "TEACHER_RUBRIC_ONLY" not in pupil.text
    assert all(p["kind"] == "ARKUSZ" for p in pupil.json()["pages"])
    assert len(pupil.json()["pages"]) == 2 and len(teacher.json()["pages"]) == 5
    assert "TEACHER_RUBRIC_ONLY" in teacher.text


def test_cross_owner_cannot_read_approve_or_export(student_client, bank, db_engine):
    saved = student_client.post("/cke-bank/sets", json=payload(student_client, bank)).json()
    other = uuid4()
    with Session(db_engine) as session:
        session.add(User(id=other, display_name="Second synthetic owner"))
        session.commit()
    app.dependency_overrides[require_tutor] = lambda: other
    try:
        assert student_client.get("/cke-bank/sets").json()["total"] == 0
        for suffix in ["", "/edition/student", "/edition/teacher"]:
            assert student_client.get("/cke-bank/sets/" + saved["id"] + suffix).status_code == 404
        assert student_client.post("/cke-bank/sets/" + saved["id"] + "/approve", json={
            "confirmed": True, "expected_hash": saved["review_hash"]}).status_code == 404
    finally:
        app.dependency_overrides.pop(require_tutor)


def test_invalid_selection_stale_catalog_and_unknown_properties(student_client, bank):
    data = payload(student_client, bank)
    for patch, code in [({"catalog_hash": "0" * 64}, 409), ({"task_ids": ["0" * 64]}, 422),
                        ({"task_ids": data["task_ids"] * 2}, 422), ({"status": "READY"}, 422),
                        ({"owner_id": str(uuid4())}, 422), ({"title": "<script>"}, 422)]:
        assert student_client.post("/cke-bank/sets", json={**data, **patch}).status_code == code


def test_overlapping_parent_and_subpart_rejected(student_client, bank):
    raw = copy.deepcopy(bank[1])
    raw["tasks"][1]["number"] = "1.1"
    (bank[0] / "catalog.json").write_text(json.dumps(raw), encoding="utf-8")
    data = payload(student_client, bank, [t["id"] for t in raw["tasks"][:2]])
    assert student_client.post("/cke-bank/sets", json=data).status_code == 422


def test_forged_saved_approval_fails_closed(student_client, bank, db_engine):
    saved = student_client.post("/cke-bank/sets", json=payload(student_client, bank)).json()
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(saved["id"]))
        row.status = "READY"
        session.commit()
    assert student_client.get("/cke-bank/sets/" + saved["id"]).status_code == 503
    assert student_client.get("/cke-bank/sets/" + saved["id"] + "/edition/student").status_code == 503
