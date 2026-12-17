"""Offline immutable bank release; consumes only the public archive, never a database."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from tools.cke_archive_html import _prepare, TOPICS


def safe_root(path: Path) -> Path:
    for part in (path, *path.parents):
        if part.is_symlink() or part.is_junction():
            raise ValueError("Symlinks/junctions are not allowed")
    return path.resolve()


def build(archive: Path, output: Path, finalize: bool = False) -> dict:
    archive, output = safe_root(archive), safe_root(output)
    if archive == output or archive in output.parents or output in archive.parents:
        raise ValueError("Use a separate immutable release directory")
    manifest_path = safe_root(archive / "manifest.json")
    if manifest_path.stat().st_size > 25000000:
        raise ValueError("Archive too large")
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    _prepare(raw)
    documents = raw["documents"]
    by_id = {d["id"]: d for d in documents}
    grouped = {}
    for doc in documents:
        grouped.setdefault(doc["sha256"], []).append(doc)
    if not finalize and output.exists():
        raise ValueError("Release already exists; build a new directory")
    if finalize and (output / "catalog.json").exists():
        raise ValueError("Published releases are immutable")
    output.mkdir(parents=True, exist_ok=True)
    (output / "pdf").mkdir(exist_ok=True)
    result_docs = []
    for digest, mirrors in grouped.items():
        if not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("Invalid digest")
        doc = mirrors[0]
        if doc["kind"] not in {"ARKUSZ", "ZASADY"} or doc["level"] != "BASIC":
            raise ValueError("Unsupported document")
        pdf = archive / "pdf" / f"{digest}.pdf"
        if safe_root(pdf).parent != archive / "pdf" or pdf.stat().st_size > 20000000:
            raise ValueError("Unsafe file")
        content = pdf.read_bytes()
        if sha256(content).hexdigest() != digest or len(content) != doc["size_bytes"] or not content.startswith(b"%PDF-"):
            raise ValueError("PDF integrity failed")
        if not finalize:
            shutil.copyfile(pdf, output / "pdf" / pdf.name)
        count = doc["page_count"]
        if type(count) is not int or not 1 <= count <= 150:
            raise ValueError("Invalid page count")
        assets = []
        warnings = list(doc.get("metadata_warnings", []))
        if finalize:
            physical = len(list((output / "pages" / digest).glob("[0-9]*.jpg")))
            if not count <= physical <= 150:
                raise ValueError("Invalid physical page count")
            if count != physical:
                warnings.append("Liczba fizycznych stron obejmuje także końcowe strony bez tekstu.")
            count = physical
            if safe_root(output / "pdf" / pdf.name).read_bytes() != content:
                raise ValueError("Release PDF differs")
            for number in range(1, count + 1):
                path = output / "pages" / digest / f"{number}.jpg"
                if safe_root(path).parent != output / "pages" / digest:
                    raise ValueError("Unsafe image path")
                data = path.read_bytes()
                if not 100 <= len(data) <= 4000000 or not data.startswith(b"\xff\xd8\xff"):
                    raise ValueError("Invalid rendered page")
                assets.append({"sha256": sha256(data).hexdigest(), "size_bytes": len(data)})
        result_docs.append({"id": digest, "title": doc["title"], "year": doc["year"],
            "session": doc["session"] or "nieustalona", "formula": doc["formula"], "kind": doc["kind"],
            "source_url": doc["source_url"], "landing_url": doc["landing_url"],
            "size_bytes": len(content), "pages": assets, "warnings": warnings})
    tasks = []
    for task in raw["tasks"]:
        doc = by_id[task["document_id"]]
        pairs = {d.get("pair_id") for d in grouped[doc["sha256"]]} - {None, ""}
        rules = sorted({d["sha256"] for d in documents if d["kind"] == "ZASADY" and d.get("pair_id") in pairs})
        tasks.append({**task, "document_id": doc["sha256"], "rules": rules})
    result = {"schema_version": "cke-bank-v1", "documents": result_docs, "tasks": tasks, "topics": list(TOPICS)}
    plan = [{"id": digest, "pages": docs[0]["page_count"]} for digest, docs in grouped.items()]
    (output / ("catalog.json" if finalize else "render-plan.json")).write_text(
        json.dumps(result if finalize else plan, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return {"tasks": len(tasks), "documents": len(result_docs), "pages": sum(len(d["pages"]) for d in result_docs) if finalize else sum(d["pages"] for d in plan),
            "without_rules": sum(not t["rules"] for t in tasks), "published": finalize}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build(args.archive, args.output, args.finalize)))

if __name__ == "__main__":
    main()
