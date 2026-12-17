"""The CKE module must work without a database, network or AI."""
from copy import deepcopy
import hashlib
import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.cke.catalog import catalog_bytes, digest, load_catalog, search
from app.cke.importing import merge_catalog, verify_pdf, write_candidate
from app.cke.models import Catalog, SourceRecord, official_url
from app.main import app


@pytest.fixture
def catalog():
    return Catalog(records=load_catalog().records[:3])


@pytest.fixture
def cke_client(tmp_path, monkeypatch):
    token = tmp_path / "synthetic-token"
    token.write_text("c" * 64)
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "1")
    monkeypatch.setenv("AGENTAI_INTERNAL_TOKEN_FILE", str(token))
    def forbidden(*args, **kwargs):
        raise AssertionError("CKE must not use a database or AI")
    monkeypatch.setattr("app.db.engine.get_engine", forbidden)
    monkeypatch.setattr("app.ai_live.execution.send_response", forbidden)
    monkeypatch.setattr("app.cke.router.load_catalog", lambda: Catalog(records=load_catalog().records[:3]))
    with TestClient(app, base_url="http://127.0.0.1",
                    headers={"X-AgentAI-Internal": "c" * 64}) as client:
        yield client


def test_real_catalog_is_versioned_and_deterministic(catalog):
    assert len(catalog.records) == 3
    assert all(row.revision == 1 and row.formula == "2023" for row in catalog.records)
    assert len({row.id for row in catalog.records}) == 3
    assert Catalog.model_validate_json(catalog_bytes(catalog)) == catalog
    assert digest(catalog) == digest(deepcopy(catalog))


def test_authenticated_read_and_history_no_database(cke_client, catalog):
    response = cke_client.get("/cke/sources")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-agentai-service"] == "agentai-api"
    page = response.json()
    assert page["total"] == 3 and page["limit"] == 10 and page["offset"] == 0
    assert page["catalog_sha256"] == digest(catalog)
    ident = page["items"][0]["id"]
    history = cke_client.get("/cke/sources/" + ident)
    assert history.status_code == 200
    assert history.json()["versions"] == [page["items"][0]]
    assert cke_client.post("/cke/sources", json={}).status_code == 405


@pytest.mark.parametrize("query,count", [
    ("?q=ocenianie", 1), ("?q=rozwiazania", 1), ("?q=MAJ%202026", 2),
    ("?kind=INFORMATOR", 1), ("?year=2026", 2),
    ("?kind=INFORMATOR&year=2026", 0), ("?q=nieistniejacy", 0), ("?offset=10", 3),
])
def test_filters_accents_and_empty_results(cke_client, query, count):
    response = cke_client.get("/cke/sources" + query)
    assert response.status_code == 200
    assert response.json()["total"] == count
    if "offset=10" in query:
        assert response.json()["items"] == []


@pytest.mark.parametrize("query,code", [
    ("?q=x&q=y", 400), ("?owner_id=other", 400), ("?url=https://evil.example", 400),
    ("?offset=-1", 422), ("?offset=1001", 422), ("?offset=01", 422), ("?year=2001", 422),
    ("?year=NaN", 422), ("?year=2101", 422), ("?year=2026.0", 422), ("?kind=BAD", 422),
    ("?q=" + "x" * 81, 422), ("?q=%3Cscript%3E", 422), ("?q=x%00y", 422),
])
def test_invalid_search_fails(cke_client, query, code):
    assert cke_client.get("/cke/sources" + query).status_code == code


def test_access_missing_source_and_history_query(cke_client, catalog):
    assert cke_client.get("/cke/sources", headers={"X-AgentAI-Internal": "bad"}).status_code == 403
    assert cke_client.get("/cke/sources/does-not-exist").status_code == 404
    assert cke_client.get("/cke/sources/" + catalog.records[0].id + "?q=x").status_code == 400


def test_corrupt_or_missing_catalog_is_not_empty(cke_client, monkeypatch):
    def broken():
        raise ValueError("private diagnostics")
    monkeypatch.setattr("app.cke.router.load_catalog", broken)
    response = cke_client.get("/cke/sources")
    assert response.status_code == 503
    assert "items" not in response.json() and "private" not in response.text


@pytest.mark.parametrize("url", [
    "http://cke.gov.pl/images/a.pdf", "https://cke.gov.pl.evil.example/images/a.pdf",
    "https://evil.example/a.pdf", "https://cke.gov.pl@evil.example/images/a.pdf",
    "https://127.0.0.1/a.pdf", "file:///etc/passwd", "javascript:alert(1)",
    "https://cke.gov.pl:443/images/a.pdf", "https://cke.gov.pl/images/../secret",
    "https://cke.gov.pl/images/%2e%2e/secret", "https://cke.gov.pl/images/a.pdf#x",
    "https://egzaminy.gov.pl/foreign/a.pdf", "https://cke.gov.pl\\evil.example/images/a.pdf",
])
def test_unsafe_addresses_are_rejected(url):
    with pytest.raises(ValueError):
        official_url(url)


def test_invalid_metadata_and_history(catalog):
    base = catalog.records[0].model_dump()
    for change in [{"revision": True}, {"year": "2026"}, {"id": "../secret"},
                   {"title": "<script>"}, {"retrieved_on": "2026-02-30"},
                   {"sha256": "../../secrets"}, {"approval_status": "APPROVED"},
                   {"formula": "1999"}, {"tags": ["same", "same"]}]:
        with pytest.raises(ValidationError):
            SourceRecord.model_validate({**base, **change})
    with pytest.raises(ValidationError):
        Catalog(records=[catalog.records[0], catalog.records[0]])
    with pytest.raises(ValidationError):
        Catalog(records=[SourceRecord.model_validate({**base, "revision": 2})])


def synthetic_record(tmp_path, catalog, revision=1, content=b"%PDF-1.4\nsynthetic public fixture\n%%EOF"):
    digest_value = hashlib.sha256(content).hexdigest()
    (tmp_path / (digest_value + ".pdf")).write_bytes(content)
    return SourceRecord.model_validate({**catalog.records[0].model_dump(), "revision": revision,
                                       "sha256": digest_value, "size_bytes": len(content)})


def test_import_idempotency_append_and_immutability(tmp_path, catalog):
    first = synthetic_record(tmp_path, catalog)
    initial = Catalog(records=[first])
    result = merge_catalog(Catalog(records=[]), initial, tmp_path)
    assert result == initial and merge_catalog(result, initial, tmp_path) == result
    second = synthetic_record(tmp_path, catalog, 2, b"%PDF-1.4\nsecond synthetic version\n%%EOF")
    history = Catalog(records=[first, second])
    assert merge_catalog(result, history, tmp_path) == history
    assert search(history, "", None, None, 0).items == [second]
    changed = Catalog(records=[first.model_copy(update={"title": "Changed title"})])
    with pytest.raises(ValueError, match="immutable"):
        merge_catalog(result, changed, tmp_path)
    assert result == initial


def test_fingerprint_size_and_signature(tmp_path, catalog):
    row = synthetic_record(tmp_path, catalog)
    path = tmp_path / (row.sha256 + ".pdf")
    verify_pdf(tmp_path, row.sha256, row.size_bytes)
    path.write_bytes(b"%PDF-1.4\ntampered public fixture\n%%EOF")
    with pytest.raises(ValueError):
        verify_pdf(tmp_path, row.sha256, row.size_bytes)
    row = synthetic_record(tmp_path, catalog, content=b"not a PDF document")
    with pytest.raises(ValueError):
        verify_pdf(tmp_path, row.sha256, row.size_bytes)
    with pytest.raises(FileNotFoundError):
        verify_pdf(tmp_path, "f" * 64, 20)


def test_candidate_never_overwrites_and_cli_fails_without_partial_import(tmp_path, catalog):
    row = synthetic_record(tmp_path, catalog)
    candidate = Catalog(records=[row])
    output = tmp_path / "output.json"
    write_candidate(candidate, output)
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        write_candidate(Catalog(records=[]), output)
    assert output.read_bytes() == before
    base, manifest, rejected = tmp_path / "base.json", tmp_path / "manifest.json", tmp_path / "rejected.json"
    base.write_bytes(catalog_bytes(Catalog(records=[])))
    manifest.write_bytes(catalog_bytes(candidate))
    (tmp_path / (row.sha256 + ".pdf")).write_bytes(b"tampered")
    result = subprocess.run([sys.executable, "-m", "tools.cke_import", "--base", str(base),
        "--manifest", str(manifest), "--pdf-dir", str(tmp_path), "--output", str(rejected)],
        capture_output=True, text=True)
    assert result.returncode == 1 and not rejected.exists()
    assert "IMPORT CKE FAILED" in result.stdout and not result.stderr
    assert json.loads(base.read_text())["records"] == []


def test_catalog_read_is_size_limited(tmp_path):
    path = tmp_path / "too-large.json"
    path.write_bytes(b" " * 4_000_001)
    with pytest.raises(ValueError):
        load_catalog(path)


def test_pagination_is_stable_and_latest_only(catalog):
    template = catalog.records[0].model_dump()
    rows = [SourceRecord.model_validate({**template, "id": f"source-{i:02d}"}) for i in range(23)]
    all_rows = Catalog(records=rows)
    first = search(all_rows, "", None, None, 0)
    second = search(all_rows, "", None, None, 10)
    last = search(all_rows, "", None, None, 20)
    assert [len(p.items) for p in (first, second, last)] == [10, 10, 3]
    assert len({row.id for page in (first, second, last) for row in page.items}) == 23


def test_expanded_official_archive_is_searchable_and_deduplicated():
    catalog = load_catalog()
    assert len(catalog.records) >= 79
    assert len({row.sha256 for row in catalog.records}) == len(catalog.records)
    assert {row.formula for row in catalog.records} == {"2002", "2015", "2023"}
    for year in (2003, 2015, 2023, 2025, 2026):
        assert search(catalog, "", "ARKUSZ", year, 0).total > 0
    assert Catalog.model_validate_json(catalog_bytes(catalog)) == catalog


@pytest.mark.parametrize("url", [
    "https://www.oke.waw.pl/wp-content/uploads/Materia%C5%82y/test.pdf",
    "https://www.oke.poznan.pl/cms,1088,rok_2025.htm",
    "https://oke.jaworzno.pl/www3/test.pdf",
])
def test_official_oke_links_support_polish_encoded_paths(url):
    assert official_url(url) == url


@pytest.mark.parametrize("url", [
    "https://oke.waw.pl.evil.example/a.pdf", "https://oke.waw.pl:443/a.pdf",
    "https://oke.waw.pl/%252e%252e/a.pdf", "https://oke.waw.pl/%0d%0a.pdf",
    "https://oke.waw.pl/%5cevil", "https://oke.waw.pl/%ZZ.pdf",
])
def test_oke_link_boundaries_remain_strict(url):
    with pytest.raises(ValueError):
        official_url(url)


@pytest.mark.parametrize("year", [2002, 2003, 2015, 2020, 2023, 2026, 2100])
def test_historical_year_filter_reaches_real_catalog(cke_client, monkeypatch, year):
    monkeypatch.setattr("app.cke.router.load_catalog", load_catalog)
    response = cke_client.get(f"/cke/sources?year={year}")
    assert response.status_code == 200
    expected = search(load_catalog(), "", None, year, 0)
    assert response.json() == expected.model_dump()
