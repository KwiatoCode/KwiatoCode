"""A versioned public catalog shipped with the application; runtime is read-only."""
import hashlib
import json
import unicodedata
from pathlib import Path

from app.cke.models import Catalog, Kind, SourcePage, SourceRecord

CATALOG_PATH = Path(__file__).with_name("catalog.json")
MAX_CATALOG_BYTES = 4_000_000


def load_catalog(path: Path = CATALOG_PATH) -> Catalog:
    with path.open("rb") as stream:
        raw = stream.read(MAX_CATALOG_BYTES + 1)
    if len(raw) > MAX_CATALOG_BYTES:
        raise ValueError("Catalog is too large")
    return Catalog.model_validate_json(raw)


def catalog_bytes(catalog: Catalog) -> bytes:
    return (json.dumps(catalog.model_dump(), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def digest(catalog: Catalog) -> str:
    return hashlib.sha256(catalog_bytes(catalog)).hexdigest()


def normalize(value: str) -> str:
    value = value.lower().replace("ł", "l")
    return "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))


def search(catalog: Catalog, q: str, kind: Kind | None, year: int | None, offset: int) -> SourcePage:
    latest: dict[str, SourceRecord] = {}
    for row in catalog.records:
        if row.id not in latest or row.revision > latest[row.id].revision:
            latest[row.id] = row
    tokens = normalize(q).split()
    rows = [row for row in latest.values() if
            (kind is None or row.kind == kind) and (year is None or row.year == year) and
            all(token in normalize(" ".join([row.id, row.title, row.description, *row.tags]))
                for token in tokens)]
    rows.sort(key=lambda row: (-row.year, normalize(row.title), row.id))
    return SourcePage(catalog_sha256=digest(catalog), items=rows[offset:offset + 10],
                      total=len(rows), offset=offset, q=q, kind=kind, year=year)
