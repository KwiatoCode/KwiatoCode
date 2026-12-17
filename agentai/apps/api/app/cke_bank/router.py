from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from app.auth.access import require_tutor
from app.cke.catalog import normalize
from app.cke_bank.catalog import asset, catalog
from app.cke_bank.models import CreateSet, SetRead
from app.cke_bank.service import approve_set, create_set, get_set, list_sets
from app.materials.approval_models import ApprovalRequest
from app.students.router import Database, Owner, private_response

router = APIRouter(prefix="/cke-bank", tags=["Bank źródłowych zadań CKE/OKE"],
                   dependencies=[Depends(require_tutor)])


def parameters(request: Request, allowed: set[str]) -> None:
    if any(k not in allowed or len(request.query_params.getlist(k)) != 1 for k in request.query_params):
        raise HTTPException(400, "Nieprawidłowe parametry banku.")


@router.get("/catalog")
def options(request: Request, response: Response) -> dict[str, object]:
    parameters(request, set())
    source, digest = catalog()
    private_response(response)
    return {"schema_version": "cke-bank-options-v1", "catalog_hash": digest,
            "task_count": len(source.tasks), "topics": source.topics,
            "documents": [d.model_dump(exclude={"pages"}) | {"page_count": len(d.pages)}
                          for d in source.documents],
            "unclassified_count": sum(not t.topics for t in source.tasks),
            "without_rules_count": sum(not t.rules for t in source.tasks)}


@router.get("/tasks")
def tasks(request: Request, response: Response,
          q: Annotated[str, Query(max_length=80)] = "",
          year: Annotated[int | None, Query(ge=2002, le=2100)] = None,
          topic: Annotated[str, Query(max_length=100)] = "",
          formula: Literal["", "2002", "2015", "2023"] = "",
          document: Annotated[str, Query(pattern=r"^(|[a-f0-9]{64})$")] = "",
          rules: Literal["", "yes", "no"] = "",
          offset: Annotated[int, Query(ge=0, le=50000)] = 0) -> dict[str, object]:
    parameters(request, {"q", "year", "topic", "formula", "document", "rules", "offset"})
    source, digest = catalog()
    if topic and topic not in [*source.topics, "unclassified"]:
        raise HTTPException(422, "Nieznany temat.")
    docs = {d.id: d for d in source.documents}
    words = normalize(q).split()
    result = [t for t in source.tasks if
              (year is None or docs[t.document_id].year == year) and
              (not formula or docs[t.document_id].formula == formula) and
              (not document or t.document_id == document) and
              (not topic or topic in t.topics or topic == "unclassified" and not t.topics) and
              (not rules or bool(t.rules) == (rules == "yes")) and
              all(w in normalize(" ".join([t.number, t.text_excerpt, *t.topics,
                  docs[t.document_id].title, docs[t.document_id].session])) for w in words)]
    result.sort(key=lambda t: (-docs[t.document_id].year, docs[t.document_id].title,
                              t.document_id, t.page_start, [int(n) for n in t.number.split(".")], t.id))
    private_response(response)
    return {"schema_version": "cke-bank-page-v1", "catalog_hash": digest,
            "items": result[offset:offset + 20], "total": len(result), "offset": offset, "limit": 20}


@router.get("/tasks/{ident}")
def task(ident: str, request: Request, response: Response) -> dict[str, object]:
    parameters(request, set())
    source, digest = catalog()
    result = next((t for t in source.tasks if t.id == ident), None)
    if result is None:
        raise HTTPException(404, "Nie znaleziono zadania.")
    private_response(response)
    return {"schema_version": "cke-bank-task-v1", "catalog_hash": digest, "task": result}


@router.get("/files/{digest}")
def pdf(digest: str, request: Request) -> Response:
    parameters(request, set())
    return Response(asset(digest), media_type="application/pdf", headers={
        "Cache-Control": "no-store", "X-AgentAI-Service": "agentai-api",
        "Content-Disposition": f'attachment; filename="cke-{digest}.pdf"',
        "X-Content-Type-Options": "nosniff"})


@router.get("/pages/{digest}/{page}")
def image(digest: str, page: int, request: Request) -> Response:
    parameters(request, set())
    return Response(asset(digest, page), media_type="image/jpeg", headers={
        "Cache-Control": "no-store", "X-AgentAI-Service": "agentai-api", "X-Content-Type-Options": "nosniff"})


@router.get("/sets")
def sets(owner: Owner, session: Database, request: Request, response: Response,
         offset: Annotated[int, Query(ge=0, le=1000000)] = 0) -> dict[str, object]:
    parameters(request, {"offset"})
    private_response(response)
    return list_sets(session, owner, offset)


@router.post("/sets", response_model=SetRead)
def save(data: CreateSet, owner: Owner, session: Database, request: Request, response: Response) -> SetRead:
    parameters(request, set())
    result, created = create_set(session, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result


@router.get("/sets/{ident}", response_model=SetRead)
def detail(ident: UUID, owner: Owner, session: Database, request: Request, response: Response) -> SetRead:
    parameters(request, set())
    private_response(response)
    return get_set(session, owner, ident)


@router.post("/sets/{ident}/approve", response_model=SetRead)
def approve(ident: UUID, data: ApprovalRequest, owner: Owner, session: Database,
            request: Request, response: Response) -> SetRead:
    parameters(request, set())
    private_response(response)
    return approve_set(session, owner, ident, data)


@router.get("/sets/{ident}/edition/{audience}")
def edition(ident: UUID, audience: Literal["student", "teacher"], owner: Owner, session: Database,
            request: Request, response: Response) -> dict[str, object]:
    parameters(request, set())
    result = get_set(session, owner, ident)
    if result.status != "READY":
        raise HTTPException(409, "Najpierw przejrzyj i zatwierdź zestaw.")
    snapshot = result.content.snapshot
    # Reject a missing/changed mounted release rather than substituting other pages.
    current, digest = catalog()
    if snapshot.catalog_hash != digest:
        raise HTTPException(409, "Bank zmienił się. Utwórz i sprawdź nowy zestaw.")
    docs = {d.id: d for d in current.documents}
    pages: list[dict[str, object]] = []
    seen: set[tuple[str, int]] = set()
    for t in snapshot.tasks:
        for page in range(max(1, t.page_start - 1), t.page_end + 1):
            key = (t.document_id, page)
            if key not in seen:
                seen.add(key)
                pages.append({"document_id": key[0], "page": page, "kind": "ARKUSZ",
                              "title": docs[key[0]].title})
    if audience == "teacher":
        rules_ids = list(dict.fromkeys(r for t in snapshot.tasks for r in t.rules))
        for rule in rules_ids:
            for page in range(1, len(docs[rule].pages) + 1):
                pages.append({"document_id": rule, "page": page, "kind": "ZASADY", "title": docs[rule].title})
    if len(pages) > 100:
        raise HTTPException(422, "Wydanie przekracza 100 stron. Podziel zestaw na mniejsze.")
    private_response(response)
    return {"schema_version": "cke-bank-edition-v1", "id": str(ident), "title": result.title,
            "audience": audience, "pages": pages,
            "tasks": [{"number": t.number, "points": t.points, "title": docs[t.document_id].title,
                       "source_url": docs[t.document_id].source_url, "page_start": t.page_start,
                       "page_end": t.page_end} for t in snapshot.tasks],
            "missing_rules": sum(not t.rules for t in snapshot.tasks) if audience == "teacher" else 0}
