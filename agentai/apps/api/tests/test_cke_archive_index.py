"""Offline integration checks with synthetic documents only."""

from hashlib import sha256
import json

import pytest

from tools.cke_archive_index import index_archive


def archive(
    tmp_path,
    text="Egzamin maturalny maj 2024\nPoziom podstawowy\fZadanie 1. (0–1)\nOblicz procent liczby.",
):
    raw = b"%PDF-1.4\nsynthetic test document\n%%EOF\n"
    digest = sha256(raw).hexdigest()
    (tmp_path / "pdf").mkdir()
    (tmp_path / "text").mkdir()
    (tmp_path / "pdf" / f"{digest}.pdf").write_bytes(raw)
    (tmp_path / "text" / f"{digest}.txt").write_text(text, encoding="utf-8")
    doc = dict(
        id="paper",
        title="Syntetyczny arkusz",
        kind="ARKUSZ",
        year=2024,
        session="maj",
        formula="2023",
        level="BASIC",
        sha256=digest,
        size_bytes=len(raw),
        relative_path=f"pdf/{digest}.pdf",
        source_url="https://oke.waw.pl/paper.pdf",
        landing_url="https://oke.waw.pl/index",
        pair_id="pair",
        source_agency="UNKNOWN",
        metadata_status="REQUIRES_REVIEW",
    )
    data = dict(schema_version="cke-archive-v1", documents=[doc], tasks=[], failures=[])
    (tmp_path / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    return data


def save(root, data):
    (root / "manifest.json").write_text(json.dumps(data), encoding="utf-8")


def test_offline_index_preserves_source_and_never_verifies(tmp_path):
    archive(tmp_path)
    result = index_archive(tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert result["tasks"] == 1
    assert manifest["tasks"][0]["page_start"] == 2
    assert manifest["tasks"][0]["classification_status"] == "SUGGESTED"
    assert manifest["documents"][0]["metadata_status"] == "REQUIRES_REVIEW"
    assert "verified" not in manifest["tasks"][0]
    assert "teacher_approved" not in manifest["tasks"][0]
    assert (tmp_path / "index.html").exists()
    assert (tmp_path / "coverage.json").exists()
    before = manifest["tasks"]
    index_archive(tmp_path)
    assert json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["tasks"] == before


def test_cover_conflict_is_visible_and_historical_metadata_preserved(tmp_path):
    archive(
        tmp_path,
        "Egzamin maturalny czerwiec 2020\nPoziom podstawowy\fZadanie 1 (2 pkt)\nRozwiąż równanie.",
    )
    index_archive(tmp_path)
    doc = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["documents"][0]
    assert doc["year"] == 2024 and doc["session"] == "maj"
    assert doc["cover_observed_year"] == 2020 and doc["cover_observed_month"] == 6
    assert any("Konflikt" in warning for warning in doc["metadata_warnings"])
    assert doc["metadata_status"] == "REQUIRES_REVIEW"


def test_duplicate_bytes_keep_provenance_but_do_not_duplicate_tasks(tmp_path):
    data = archive(tmp_path)
    data["documents"].append(
        {**data["documents"][0], "id": "mirror", "source_url": "https://oke.wroc.pl/mirror.pdf"}
    )
    save(tmp_path, data)
    result = index_archive(tmp_path)
    assert result["document_records"] == 2 and result["unique_pdfs"] == 1
    assert result["tasks"] == 1
    docs = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["documents"]
    assert docs[1]["duplicate_of"] == "paper"
    assert len(docs) == 2


def test_missing_text_is_reported_without_fabricated_tasks(tmp_path):
    data = archive(tmp_path)
    (tmp_path / "text" / (data["documents"][0]["sha256"] + ".txt")).unlink()
    result = index_archive(tmp_path)
    assert result["tasks"] == 0
    assert result["unique_pdfs"] == 1
    assert result["index_issues"] == [{"document_id": "paper", "reason": "TEXT_MISSING"}]


@pytest.mark.parametrize("mode", ["changed", "traversal"])
def test_integrity_or_path_violation_does_not_replace_manifest(tmp_path, mode):
    data = archive(tmp_path)
    if mode == "changed":
        (tmp_path / data["documents"][0]["relative_path"]).write_bytes(b"changed")
    else:
        data["documents"][0]["relative_path"] = "../outside.pdf"
        save(tmp_path, data)
    before = (tmp_path / "manifest.json").read_bytes()
    with pytest.raises(ValueError):
        index_archive(tmp_path)
    assert (tmp_path / "manifest.json").read_bytes() == before
    assert not (tmp_path / "index.html").exists()


def test_reindex_resets_derived_fields_after_text_disappears(tmp_path):
    data = archive(tmp_path)
    index_archive(tmp_path)
    (tmp_path / "text" / (data["documents"][0]["sha256"] + ".txt")).unlink()
    index_archive(tmp_path)
    doc = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["documents"][0]
    assert doc["task_count"] == 0
    assert "page_count" not in doc


def test_reordering_mirrors_recomputes_canonical_document(tmp_path):
    data = archive(tmp_path)
    data["documents"].append(
        {**data["documents"][0], "id": "mirror", "source_url": "https://oke.wroc.pl/mirror.pdf"}
    )
    save(tmp_path, data)
    index_archive(tmp_path)
    data = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    data["documents"].reverse()
    save(tmp_path, data)
    result = index_archive(tmp_path)
    docs = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["documents"]
    assert "duplicate_of" not in docs[0]
    assert docs[1]["duplicate_of"] == "mirror"
    assert result["by_year"]["2024"]["unique_papers"] == 1


def test_size_metadata_is_checked(tmp_path):
    data = archive(tmp_path)
    data["documents"][0]["size_bytes"] += 1
    save(tmp_path, data)
    with pytest.raises(ValueError, match="changed"):
        index_archive(tmp_path)


def test_output_symlink_is_rejected_before_any_write(tmp_path, monkeypatch):
    archive(tmp_path)
    original = type(tmp_path).is_symlink
    monkeypatch.setattr(
        type(tmp_path), "is_symlink", lambda path: path.name == "index.html" or original(path)
    )
    before = (tmp_path / "manifest.json").read_bytes()
    with pytest.raises(ValueError, match="input/output"):
        index_archive(tmp_path)
    assert (tmp_path / "manifest.json").read_bytes() == before


def test_relative_root_with_parent_segments_is_supported(tmp_path, monkeypatch):
    archive(tmp_path)
    nested = tmp_path / "work"
    nested.mkdir()
    monkeypatch.chdir(nested)
    assert index_archive(type(tmp_path)(".."))["tasks"] == 1


def test_generation_preparation_failure_keeps_visible_files(tmp_path, monkeypatch):
    from tools import cke_archive_index

    archive(tmp_path)
    index_archive(tmp_path)
    before = {
        name: (tmp_path / name).read_bytes()
        for name in ("manifest.json", "index.html", "coverage.json", "tasks.json", "CZYTAJ.md")
    }
    original = cke_archive_index.tempfile.NamedTemporaryFile
    calls = 0

    def fail_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("Synthetic full disk")
        return original(*args, **kwargs)

    monkeypatch.setattr(cke_archive_index.tempfile, "NamedTemporaryFile", fail_second)
    with pytest.raises(OSError, match="full disk"):
        index_archive(tmp_path)
    assert all((tmp_path / name).read_bytes() == content for name, content in before.items())
    assert not list(tmp_path.glob("index-*.tmp"))
