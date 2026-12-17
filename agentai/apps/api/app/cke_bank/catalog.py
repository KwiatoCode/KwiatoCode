"""Immutable, read-only local release of public examination documents."""
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
from fastapi import HTTPException
from app.cke_bank.models import Catalog


def root_path() -> Path:
    raw = os.environ.get("AGENTAI_CKE_BANK_DIR")
    if not raw:
        raise HTTPException(503, "Bank źródłowy nie jest podłączony.")
    path = Path(raw)
    if not path.is_absolute() or any(p.is_symlink() for p in (path, *path.parents)):
        raise HTTPException(503, "Nieprawidłowe podłączenie banku.")
    return path.resolve()


@lru_cache(maxsize=2)
def load_release(root: str) -> tuple[Catalog, str]:
    path = Path(root) / "catalog.json"
    if path.is_symlink() or path.stat().st_size > 25000000:
        raise ValueError("Invalid catalogue")
    raw = path.read_bytes()
    return Catalog.model_validate_json(raw), sha256(raw).hexdigest()


def catalog() -> tuple[Catalog, str]:
    try:
        return load_release(str(root_path()))
    except (OSError, ValueError):
        raise HTTPException(503, "Nie potwierdzono odczytu banku. Dane nie zostały zmienione.") from None


def asset(digest: str, page: int | None = None) -> bytes:
    data, _ = catalog()
    doc = next((d for d in data.documents if d.id == digest), None)
    if doc is None or (page is not None and not 1 <= page <= len(doc.pages)):
        raise HTTPException(404, "Nie znaleziono strony.")
    relative = f"pdf/{digest}.pdf" if page is None else f"pages/{digest}/{page}.jpg"
    expected_hash = digest if page is None else doc.pages[page - 1].sha256
    expected_size = doc.size_bytes if page is None else doc.pages[page - 1].size_bytes
    root = root_path()
    path = root / relative
    try:
        if any(p.is_symlink() for p in (path, path.parent, path.parent.parent)) or not path.resolve().is_relative_to(root):
            raise ValueError("Invalid path")
        if path.stat().st_size != expected_size:
            raise ValueError("Invalid size")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != expected_hash:
            raise ValueError("Invalid asset hash")
        if not raw.startswith(b"%PDF-" if page is None else b"\xff\xd8\xff"):
            raise ValueError("Invalid asset format")
        return raw
    except (OSError, ValueError):
        raise HTTPException(503, "Plik banku wymaga sprawdzenia integralności.") from None
