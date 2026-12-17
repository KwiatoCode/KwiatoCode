from typing import Annotated, cast
import re
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from app.cke.catalog import digest, load_catalog, search
from app.cke.models import Catalog, Kind, SOURCE_ID, SourceHistory, SourcePage
from app.auth.access import require_tutor
from app.students.router import private_response

router = APIRouter(prefix="/cke/sources", tags=["Źródła CKE"],
                   dependencies=[Depends(require_tutor)])


def catalog_dependency() -> Catalog:
    try:
        return load_catalog()
    except (OSError, ValueError):
        raise HTTPException(503, "Nie potwierdzono odczytu katalogu CKE.") from None


CatalogData = Annotated[Catalog, Depends(catalog_dependency)]


@router.get("", response_model=SourcePage)
def sources(request: Request, response: Response, catalog: CatalogData) -> SourcePage:
    params = request.query_params
    if any(key not in {"q", "kind", "year", "offset"} or len(params.getlist(key)) != 1 for key in params):
        raise HTTPException(400, "Nieprawidłowe parametry katalogu.")
    q = params.get("q", "").strip()
    kind_value = params.get("kind")
    year_value = params.get("year")
    offset_value = params.get("offset", "0")
    if len(q) > 80 or any(unicodedata.category(c).startswith("C") or c in "<>" for c in q):
        raise HTTPException(422, "Wpisz do 80 znaków zwykłego tekstu.")
    kind: Kind | None = None
    if kind_value is not None:
        if kind_value not in ("INFORMATOR", "ARKUSZ", "ZASADY"):
            raise HTTPException(422, "Nieznany rodzaj dokumentu.")
        kind = cast(Kind, kind_value)
    if year_value is not None and (not re.fullmatch(r"[0-9]{4}", year_value)
                                   or not 2002 <= int(year_value) <= 2100):
        raise HTTPException(422, "Nieprawidłowy rok dokumentu.")
    if not re.fullmatch(r"0|[1-9][0-9]{0,3}", offset_value) or int(offset_value) > 1000:
        raise HTTPException(422, "Nieprawidłowa strona.")
    private_response(response)
    return search(catalog, q, kind, int(year_value) if year_value else None, int(offset_value))


@router.get("/{source_id}", response_model=SourceHistory)
def history(source_id: str, request: Request, response: Response, catalog: CatalogData) -> SourceHistory:
    if request.query_params:
        raise HTTPException(400, "Historia nie przyjmuje parametrów.")
    if not 3 <= len(source_id) <= 80 or not re.fullmatch(SOURCE_ID, source_id):
        raise HTTPException(404, "Nie znaleziono źródła.")
    versions = sorted((row for row in catalog.records if row.id == source_id),
                      key=lambda row: row.revision, reverse=True)
    if not versions:
        raise HTTPException(404, "Nie znaleziono źródła.")
    private_response(response)
    return SourceHistory(catalog_sha256=digest(catalog), source_id=source_id, versions=versions)
