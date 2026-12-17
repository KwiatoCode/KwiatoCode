"""Offline import validates public PDF fingerprints. No URLs are fetched or executed."""
import hashlib
from pathlib import Path

from app.cke.catalog import catalog_bytes
from app.cke.models import Catalog


def verify_pdf(directory: Path, sha256: str, size_bytes: int) -> None:
    # Filename is derived only from a validated SHA256, never a supplied path.
    root = directory.resolve(strict=True)
    path = root / (sha256 + ".pdf")
    if path.is_symlink() or path.resolve(strict=True).parent != root or not path.is_file():
        raise ValueError("Expected a regular PDF inside the import directory")
    with path.open("rb") as stream:
        data = stream.read(20_000_001)
    verify_pdf_data(data, sha256, size_bytes)


def verify_pdf_data(data: bytes, sha256: str, size_bytes: int) -> None:
    if len(data) != size_bytes or not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
        raise ValueError("PDF size or signature differs")
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("PDF fingerprint differs")


def merge_catalog(base: Catalog, incoming: Catalog, directory: Path) -> Catalog:
    # Complete validation happens before the caller may create an output file.
    for row in incoming.records:
        verify_pdf(directory, row.sha256, row.size_bytes)
    return merge_metadata(base, incoming)


def merge_metadata(base: Catalog, incoming: Catalog) -> Catalog:
    existing = {(row.id, row.revision): row for row in base.records}
    merged = list(base.records)
    for row in incoming.records:
        old = existing.get((row.id, row.revision))
        if old is not None:
            if old != row:
                raise ValueError("Existing revisions are immutable")
        else:
            merged.append(row)
    return Catalog(records=sorted(merged, key=lambda row: (row.id, row.revision)))


def write_candidate(catalog: Catalog, output: Path) -> None:
    data = catalog_bytes(catalog)
    if len(data) > 4_000_000:
        raise ValueError("Catalog is too large")
    # Never overwrite the base, an existing candidate or an application file.
    with output.open("xb") as stream:
        stream.write(data)
