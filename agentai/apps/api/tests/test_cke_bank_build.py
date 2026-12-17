"""Offline public-release integrity checks; no live archive or database."""
from hashlib import sha256
import json
from pathlib import Path
import pytest
from tests.test_cke_archive_html import manifest
from tools.cke_bank_build import build


def archive(tmp_path: Path):
    root = tmp_path / "archive"
    (root / "pdf").mkdir(parents=True)
    raw = manifest()
    for index, doc in enumerate(raw["documents"]):
        data = b"%PDF-1.7 synthetic " + str(index).encode() + b" " * 200
        digest = sha256(data).hexdigest()
        doc.update(sha256=digest, size_bytes=len(data), relative_path=f"pdf/{digest}.pdf", page_count=3)
        (root / doc["relative_path"]).write_bytes(data)
    raw["tasks"][0]["id"] = sha256(b"task").hexdigest()
    (root / "manifest.json").write_text(json.dumps(raw), encoding="utf-8")
    return root, raw


def render(output: Path, raw):
    for doc in raw["documents"]:
        folder = output / "pages" / doc["sha256"]
        folder.mkdir(parents=True)
        for page in range(1, 5):
            (folder / f"{page}.jpg").write_bytes(b"\xff\xd8\xff" + b" " * 200)


def test_publish_pairs_hashes_physical_pages_and_immutable_release(tmp_path):
    root, raw = archive(tmp_path)
    output = tmp_path / "release"
    assert build(root, output)["published"] is False
    render(output, raw)
    report = build(root, output, True)
    assert report == {"tasks": 1, "documents": 2, "pages": 8, "without_rules": 0, "published": True}
    catalog = json.loads((output / "catalog.json").read_text(encoding="utf-8"))
    assert catalog["tasks"][0]["rules"] == [raw["documents"][1]["sha256"]]
    assert len(catalog["documents"][0]["pages"]) == 4
    assert catalog["documents"][0]["warnings"]
    with pytest.raises(ValueError, match="immutable"):
        build(root, output, True)
    with pytest.raises(ValueError, match="already exists"):
        build(root, output)


def test_source_tampering_rejected(tmp_path):
    root, raw = archive(tmp_path)
    (root / raw["documents"][0]["relative_path"]).write_bytes(b"%PDF-altered")
    with pytest.raises(ValueError, match="integrity"):
        build(root, tmp_path / "release")


def test_release_pdf_change_and_missing_image_rejected(tmp_path):
    root, raw = archive(tmp_path)
    output = tmp_path / "release"
    build(root, output)
    render(output, raw)
    target = output / raw["documents"][0]["relative_path"]
    original = target.read_bytes()
    target.write_bytes(b"%PDF-changed")
    with pytest.raises(ValueError, match="differs"):
        build(root, output, True)
    target.write_bytes(original)
    (output / "pages" / raw["documents"][0]["sha256"] / "2.jpg").unlink()
    with pytest.raises(FileNotFoundError):
        build(root, output, True)
    assert not (output / "catalog.json").exists()


def test_nested_output_and_linked_manifest_rejected(tmp_path):
    root, _ = archive(tmp_path)
    with pytest.raises(ValueError, match="separate"):
        build(root, root / "release")
    path = root / "manifest.json"
    external = tmp_path / "external.json"
    path.rename(external)
    try:
        path.symlink_to(external)
    except OSError:
        pytest.skip("Symlink creation requires OS permission")
    with pytest.raises(ValueError, match="Symlinks"):
        build(root, tmp_path / "release")
