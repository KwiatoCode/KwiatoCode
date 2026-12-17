"""Collector tests use synthetic PDF bytes and stdlib mocks; never the network."""

from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import Mock
from urllib.request import Request

import pytest

from tools import cke_archive as archive

URL_A = "https://cke.gov.pl/synthetic/Matematyka_A.pdf"
URL_B = "https://cke.gov.pl/synthetic/Matematyka_B.pdf"
URL_C = "https://oke.wroc.pl/synthetic/Matematyka_C.pdf"
PDF = b"%PDF-1.4\nsynthetic test content only\n%%EOF\n"


def candidate(url=URL_A, identifier="doc-a"):
    return {
        "id": identifier,
        "source_url": url,
        "kind": "ARKUSZ",
        "landing_url": "https://cke.gov.pl/index",
    }


def read_manifest(root):
    return json.loads((root / "manifest.json").read_text(encoding="utf-8"))


def transport(monkeypatch, responses):
    calls = []
    monkeypatch.setattr(archive.Fetcher, "_allowed", lambda self, url: None)

    def read(self, url, limit):
        calls.append(url)
        response = responses[url]
        if isinstance(response, Exception):
            raise response
        return response, url, "application/pdf"

    monkeypatch.setattr(archive.Fetcher, "_read", read)
    return calls


def manifest(root, documents=None, failures=None):
    data = {
        "documents": documents or [],
        "tasks": [{"id": "existing-task"}],
        "failures": failures or [],
    }
    (root / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    return data


def test_portal_math_filter_rejects_mislabeled_wos_and_upgrades_http():
    html = """<input name="formula" value="F2023"><input name="exam_session" value="2024-05">
    <section data-document-group><h4>Matematyka — poziom podstawowy</h4>
    <a class="document-files__file" href="http://cke.gov.pl/MMA-P0-100.pdf" aria-label="Arkusz"></a>
    <a class="document-files__file" href="https://cke.gov.pl/MWO-P0-100.pdf" aria-label="Arkusz"></a>
    <a class="document-files__file" href="https://cke.gov.pl/Matematyka-zasady.pdf" aria-label="Zasady oceniania"></a>
    <a class="document-files__file" href="https://evil.invalid/Matematyka.pdf" aria-label="Arkusz"></a></section>
    <section data-document-group><h4>Wiedza o społeczeństwie</h4>
    <a class="document-files__file" href="https://cke.gov.pl/MWO.pdf" aria-label="Arkusz"></a></section>"""
    records, _, excluded = archive.portal_records(html, "https://egzaminy.gov.pl/index")
    assert len(records) == 2
    assert records[0]["source_url"] == "https://cke.gov.pl/MMA-P0-100.pdf"
    assert records[0]["kind"] == "ARKUSZ" and records[1]["kind"] == "ZASADY"
    assert records[0]["pair_id"] == records[1]["pair_id"]
    assert {item["reason"] for item in excluded} == {"SUBJECT_CODE_CONFLICT", "INVALID_SOURCE_URL"}


@pytest.mark.parametrize(
    "url",
    [
        "http://cke.gov.pl/a.pdf",
        "https://evil.invalid/a.pdf",
        "https://cke.gov.pl.evil.invalid/a.pdf",
        "https://user:password@cke.gov.pl/a.pdf",
        "https://@cke.gov.pl/a.pdf",
        "https://cke.gov.pl:444/a.pdf",
        "https://cke.gov.pl:bad/a.pdf",
        "https://cke.gov.pl/../a.pdf",
        "https://cke.gov.pl/%2e%2e/a.pdf",
        "https://cke.gov.pl/%252e%252e/a.pdf",
        "https://cke.gov.pl/a.pdf#part",
        "https://cke.gov.pl/a%0d%0a.pdf",
        "https://cke.gov.pl/a%5cb.pdf",
    ],
)
def test_only_safe_official_https_urls_are_accepted(url):
    with pytest.raises(ValueError):
        archive.official_url(url)


def test_redirects_keep_the_official_https_boundary():
    request = Request(URL_A)
    handler = archive.OfficialRedirect()
    redirected = handler.redirect_request(request, None, 302, "Found", {}, URL_B)
    assert redirected.full_url == URL_B
    for target in ("https://evil.invalid/a.pdf", "http://cke.gov.pl/a.pdf"):
        with pytest.raises(ValueError):
            handler.redirect_request(request, None, 302, "Found", {}, target)


@pytest.mark.parametrize(
    "raw", [b"<html>not a PDF</html>", b"%PDF-1.4\ntruncated", b"garbage%%EOF"]
)
def test_pdf_signature_and_eof_are_required(tmp_path, monkeypatch, raw):
    transport(monkeypatch, {URL_A: raw})
    assert archive.collect(tmp_path, [candidate()]) == []
    assert len(read_manifest(tmp_path)["failures"]) == 1
    assert not (tmp_path / "pdf").exists()


def test_download_content_deduplication_and_cached_idempotence(tmp_path, monkeypatch):
    calls = transport(monkeypatch, {URL_A: PDF, URL_B: PDF})
    rows = [candidate(), candidate(URL_B, "doc-b")]
    result = archive.collect(tmp_path, rows)
    assert len(result) == 2
    assert len(list((tmp_path / "pdf").glob("*.pdf"))) == 1
    assert result[0]["sha256"] == result[1]["sha256"] == sha256(PDF).hexdigest()
    assert calls == [URL_A, URL_B]
    archived = read_manifest(tmp_path)
    archive.collect(tmp_path, rows)
    assert calls == [URL_A, URL_B]
    assert read_manifest(tmp_path)["documents"] == archived["documents"]
    assert read_manifest(tmp_path)["failures"] == []


@pytest.mark.parametrize(
    "relative",
    [
        "../outside.pdf",
        "/tmp/outside.pdf",
        "pdf/../outside.pdf",
        "pdf\\outside.pdf",
        "pdf/wrong.pdf",
    ],
)
def test_untrusted_cached_path_is_rejected_before_any_pdf_read(tmp_path, monkeypatch, relative):
    record = {**candidate(), "sha256": sha256(PDF).hexdigest(), "relative_path": relative}
    manifest(tmp_path, [record])
    calls = transport(monkeypatch, {})
    read_bytes = Mock(side_effect=AssertionError("Unsafe PDF read"))
    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    archive.collect(tmp_path, [candidate()])
    read_bytes.assert_not_called()
    assert calls == []
    assert "path" in read_manifest(tmp_path)["failures"][0]["detail"].lower()


def test_mismatched_digest_and_altered_cached_file_are_reported(tmp_path, monkeypatch):
    calls = transport(monkeypatch, {URL_A: PDF})
    document = archive.collect(tmp_path, [candidate()])[0]
    (tmp_path / document["relative_path"]).write_bytes(PDF + b"changed")
    archive.collect(tmp_path, [candidate()])
    assert calls == [URL_A]
    assert "changed" in read_manifest(tmp_path)["failures"][0]["detail"]


def test_invalid_url_missing_id_and_colliding_id_do_not_stop_other_candidates(
    tmp_path, monkeypatch
):
    calls = transport(monkeypatch, {URL_A: PDF, URL_C: PDF})
    rows = [
        candidate("https://evil.invalid/a.pdf", "bad-url"),
        {"source_url": URL_B},
        candidate(),
        candidate(URL_B, "doc-a"),
        candidate(URL_C, "doc-c"),
    ]
    result = archive.collect(tmp_path, rows)
    assert {row["id"] for row in result} == {"doc-a", "doc-c"}
    assert calls == [URL_A, URL_C]
    failures = read_manifest(tmp_path)["failures"]
    assert {failure["url"] for failure in failures} == {"https://evil.invalid/a.pdf", URL_B}
    assert any("another source" in failure["detail"] for failure in failures)


def test_missing_id_is_an_explicit_per_candidate_failure(tmp_path, monkeypatch):
    calls = transport(monkeypatch, {})
    archive.collect(tmp_path, [{"source_url": URL_A}])
    assert calls == []
    assert "id must be" in read_manifest(tmp_path)["failures"][0]["detail"]


def test_unresolved_failures_survive_unrelated_and_empty_collections(tmp_path, monkeypatch):
    manifest(
        tmp_path, failures=[{"url": URL_B, "error": "OldFailure", "detail": "still unresolved"}]
    )
    transport(monkeypatch, {URL_A: PDF})
    archive.collect(tmp_path, [candidate()])
    archive.collect(tmp_path, [])
    data = read_manifest(tmp_path)
    assert len(data["documents"]) == 1
    assert data["tasks"] == [{"id": "existing-task"}]
    assert data["failures"] == [{"url": URL_B, "error": "OldFailure", "detail": "still unresolved"}]
    assert data["schema_version"] == "cke-archive-v1"


def test_successful_retry_resolves_only_the_retried_failure(tmp_path, monkeypatch):
    manifest(
        tmp_path,
        failures=[{"url": URL_A, "error": "OldFailure"}, {"url": URL_B, "error": "OtherFailure"}],
    )
    transport(monkeypatch, {URL_A: PDF})
    archive.collect(tmp_path, [candidate()])
    assert read_manifest(tmp_path)["failures"] == [{"url": URL_B, "error": "OtherFailure"}]


def test_zero_candidates_still_writes_a_manifest(tmp_path, monkeypatch):
    transport(monkeypatch, {})
    assert archive.collect(tmp_path, []) == []
    assert read_manifest(tmp_path)["documents"] == []


def test_candidate_limit_is_checked_before_network_or_partial_manifest(tmp_path, monkeypatch):
    assert archive.CANDIDATE_LIMIT == 2000
    calls = transport(monkeypatch, {})
    with pytest.raises(ValueError, match="2000"):
        archive.collect(tmp_path, [candidate()] * 2001)
    assert calls == []
    assert not (tmp_path / "manifest.json").exists()


def test_total_limit_counts_unique_bytes_and_blocks_before_extra_file_write(tmp_path, monkeypatch):
    second = PDF.replace(b"content", b"CONTEnt")
    third = PDF.replace(b"content", b"ContenT")
    monkeypatch.setattr(archive, "TOTAL_PDF_LIMIT", len(PDF) + len(second))
    transport(monkeypatch, {URL_A: PDF, URL_B: second, URL_C: third})
    result = archive.collect(
        tmp_path, [candidate(), candidate(URL_B, "doc-b"), candidate(URL_C, "doc-c")]
    )
    assert len(result) == 2
    assert (
        sum(path.stat().st_size for path in (tmp_path / "pdf").iterdir()) == archive.TOTAL_PDF_LIMIT
    )
    assert "total PDF size limit" in read_manifest(tmp_path)["failures"][0]["detail"]


def test_duplicate_content_fits_even_at_total_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "TOTAL_PDF_LIMIT", len(PDF))
    transport(monkeypatch, {URL_A: PDF, URL_B: PDF})
    assert len(archive.collect(tmp_path, [candidate(), candidate(URL_B, "doc-b")])) == 2
    assert read_manifest(tmp_path)["failures"] == []


def test_pdf_individual_limit_is_enforced_even_with_mock_transport(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "PDF_LIMIT", len(PDF) - 1)
    transport(monkeypatch, {URL_A: PDF})
    archive.collect(tmp_path, [candidate()])
    assert "size limit" in read_manifest(tmp_path)["failures"][0]["detail"]


def test_atomic_replace_preserves_old_manifest_if_replacement_fails(tmp_path, monkeypatch):
    previous = manifest(tmp_path)
    transport(monkeypatch, {})
    replace_file = Mock(side_effect=OSError("Synthetic replacement failure"))
    monkeypatch.setattr(archive.os, "replace", replace_file)
    with pytest.raises(OSError, match="replacement failure"):
        archive.collect(tmp_path, [])
    assert read_manifest(tmp_path) == previous
    assert list(tmp_path.glob("manifest-*.tmp")) == []
    replace_file.assert_called_once()
    source, target = replace_file.call_args.args
    assert source != target and target == tmp_path / "manifest.json"


def test_ambiguous_existing_manifest_is_rejected_before_network(tmp_path, monkeypatch):
    manifest(tmp_path, [candidate(), candidate(URL_B, "doc-a")])
    calls = transport(monkeypatch, {})
    with pytest.raises(ValueError, match="conflicting"):
        archive.collect(tmp_path, [])
    assert calls == []


def test_verified_jaworzno_hosts_are_accepted():
    for host in ("oke.jaworzno.pl", "www.oke.jaworzno.pl"):
        url = f"https://{host}/synthetic/Matematyka.pdf"
        assert archive.official_url(url) == url


def test_orphaned_pdf_bytes_also_count_towards_the_total_limit(tmp_path, monkeypatch):
    folder = tmp_path / "pdf"
    folder.mkdir()
    (folder / f"{sha256(PDF).hexdigest()}.pdf").write_bytes(PDF)
    monkeypatch.setattr(archive, "TOTAL_PDF_LIMIT", len(PDF))
    transport(monkeypatch, {URL_A: PDF.replace(b"content", b"CONTEnt")})
    assert archive.collect(tmp_path, [candidate()]) == []
    assert len(list(folder.iterdir())) == 1
    assert "total PDF size limit" in read_manifest(tmp_path)["failures"][0]["detail"]


def test_cached_collection_writes_manifest_and_resolves_its_previous_failure(tmp_path, monkeypatch):
    calls = transport(monkeypatch, {URL_A: PDF})
    archive.collect(tmp_path, [candidate()])
    data = read_manifest(tmp_path)
    data["failures"] = [{"url": URL_A, "error": "PreviousTransientFailure"}]
    (tmp_path / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    real_replace = archive.os.replace
    replace_file = Mock(wraps=real_replace)
    monkeypatch.setattr(archive.os, "replace", replace_file)
    archive.collect(tmp_path, [candidate()])
    replace_file.assert_called_once()
    assert read_manifest(tmp_path)["failures"] == []
    assert calls == [URL_A]


def test_untrusted_final_pdf_url_is_rejected_before_a_file_is_written(tmp_path, monkeypatch):
    monkeypatch.setattr(archive.Fetcher, "_allowed", lambda self, url: None)
    monkeypatch.setattr(
        archive.Fetcher,
        "_read",
        lambda self, url, limit: (PDF, "https://evil.invalid/a.pdf", "application/pdf"),
    )
    assert archive.collect(tmp_path, [candidate()]) == []
    assert not (tmp_path / "pdf").exists()
    assert "Unsupported public source URL" in read_manifest(tmp_path)["failures"][0]["detail"]

def test_successful_https_retry_resolves_prior_http_failure(tmp_path, monkeypatch):
    transport(monkeypatch, {URL_A: PDF})
    manifest(tmp_path, failures=[{'url': URL_A.replace('https://', 'http://'), 'error': 'ValueError'}])
    archive.collect(tmp_path, [candidate()])
    assert read_manifest(tmp_path)['failures'] == []