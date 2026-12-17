"""Build a local searchable task index from previously downloaded public PDFs.

Run Poppler separately in an isolated container. This command is offline and
never imports the application, opens a database or marks a task VERIFIED.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
import os

from tools.cke_archive_html import render_archive
from tools.cke_archive_tasks import classify_document_cover, extract_tasks

MONTHS = (
    "styczen",
    "luty",
    "marzec",
    "kwiecien",
    "maj",
    "czerwiec",
    "lipiec",
    "sierpien",
    "wrzesien",
    "pazdziernik",
    "listopad",
    "grudzien",
)


def _safe_paths(root: Path):
    for path in (root, *root.parents):
        if path.is_symlink() or path.is_junction():
            raise ValueError("Archive cannot use symbolic links or junctions")
    for name in (
        "manifest.json",
        "tasks.json",
        "coverage.json",
        "index.html",
        "CZYTAJ.md",
        "pdf",
        "text",
    ):
        path = root / name
        if path.is_symlink() or path.is_junction() or path.resolve().parent != root:
            raise ValueError("Archive input/output cannot leave its dedicated folder")


def _publish(root: Path, outputs: dict[str, str]):
    # Prepare the complete generation before replacing any visible output.
    # Individual replacements are atomic; rerun after an interrupted publication.
    pending = []
    try:
        for name, content in outputs.items():
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=root, prefix="index-", suffix=".tmp", delete=False
            ) as output:
                temporary = Path(output.name)
                pending.append((temporary, root / name))
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
        for temporary, target in pending:
            temporary.replace(target)
    finally:
        for temporary, _ in pending:
            temporary.unlink(missing_ok=True)


def _encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def index_archive(root: Path) -> dict:
    root = Path(os.path.abspath(root))
    _safe_paths(root)
    root = root.resolve()
    manifest_path = root / "manifest.json"
    if manifest_path.stat().st_size > 25_000_000:
        raise ValueError("Manifest exceeds 25 MB")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "cke-archive-v1":
        raise ValueError("Unsupported archive schema")
    documents = manifest["documents"]
    if len(documents) > 2000:
        raise ValueError("Too many documents")
    tasks, issues, unique = [], [], {}
    pdf_hashes = set()
    for doc in documents:
        digest = doc["sha256"]
        if not re.fullmatch("[0-9a-f]{64}", digest) or doc["relative_path"] != f"pdf/{digest}.pdf":
            raise ValueError("Unsafe local PDF path")
        pdf = root / doc["relative_path"]
        if not pdf.resolve().is_relative_to(root) or pdf.is_symlink():
            raise ValueError("PDF must remain inside archive")
        if (
            pdf.stat().st_size != doc["size_bytes"]
            or pdf.stat().st_size > 20_000_000
            or sha256(pdf.read_bytes()).hexdigest() != digest
        ):
            raise ValueError("Archived PDF changed")
        for field in ("year", "level", "session"):
            if "index_observed_" + field in doc:
                doc[field] = doc.pop("index_observed_" + field)
        pdf_hashes.add(digest)
        for derived in (
            "duplicate_of",
            "task_count",
            "page_count",
            "cover_observed_year",
            "cover_observed_month",
            "cover_observed_level",
            "cover_observed_session",
        ):
            doc.pop(derived, None)
        doc["task_count"] = 0
        duplicate_id = unique.get(digest)
        if duplicate_id is None:
            unique[digest] = doc["id"]
        else:
            doc["duplicate_of"] = duplicate_id
        doc["metadata_status"] = "REQUIRES_REVIEW"
        doc["metadata_warnings"] = list(
            dict.fromkeys(
                warning
                for warning in doc.get("metadata_warnings", [])
                if not warning.startswith(
                    (
                        "Identyczny PDF",
                        "Brak jawnego oznaczenia",
                        "Niejednoznaczne oznaczenia",
                        "Nie rozpoznano nagłówków",
                        "Brak odczytanego tekstu",
                        "Konflikt metadanych year:",
                        "Konflikt metadanych level:",
                        "Konflikt miesiąca:",
                    )
                )
            )
        )
        text_path = root / "text" / f"{digest}.txt"
        if not text_path.resolve().is_relative_to(root) or text_path.is_symlink():
            raise ValueError("Text must remain inside archive")
        if not text_path.exists():
            issues.append({"document_id": doc["id"], "reason": "TEXT_MISSING"})
            doc["metadata_warnings"].append(
                "Brak odczytanego tekstu. Dostępny PDF wymaga indeksowania."
            )
            continue
        if text_path.stat().st_size > 5_000_000:
            raise ValueError("Extracted text exceeds 5 MB")
        text = text_path.read_text(encoding="utf-8")
        observed = classify_document_cover(text)
        doc.update({key: value for key, value in observed.items() if key != "metadata_warnings"})
        warnings = doc["metadata_warnings"] + observed["metadata_warnings"]
        for field in ("year", "level"):
            value = observed[f"cover_observed_{field}"]
            if value is not None and value != doc.get(field):
                warnings.append(
                    f"Konflikt metadanych {field}: indeks={doc.get(field)}, okładka={value}. Zachowano dane indeksu źródłowego; wymagany przegląd."
                )
        month = observed["cover_observed_month"]
        if (
            month is not None
            and doc.get("session") in MONTHS
            and doc["session"] != MONTHS[month - 1]
        ):
            warnings.append(
                f"Konflikt miesiąca: indeks={doc['session']}, okładka={MONTHS[month - 1]}. Zachowano dane indeksu źródłowego; wymagany przegląd."
            )
        # Exact byte duplicates have one task index. Keep every official URL and
        # its scoring pair, so provenance is not lost by deduplication.
        if duplicate_id is not None:
            warnings.append(
                "Identyczny PDF jest już w bibliotece. Zadania zindeksowano przy pierwszej kopii: "
                + duplicate_id
            )
        else:
            found = extract_tasks(doc, text)
            tasks.extend(found)
            doc["task_count"] = len(found)
            doc["page_count"] = len(text.rstrip("\f").split("\f"))
            if doc["kind"] == "ARKUSZ" and not found:
                issues.append({"document_id": doc["id"], "reason": "NO_TASK_HEADINGS"})
                warnings.append(
                    "Nie rozpoznano nagłówków zadań. Dostępny jest oryginalny PDF; wymaga ręcznego indeksowania."
                )
        doc["metadata_warnings"] = list(dict.fromkeys(warnings))
    tasks.sort(
        key=lambda task: (
            next((-(doc["year"] or 0) for doc in documents if doc["id"] == task["document_id"]), 0),
            task["document_id"],
            tuple(int(n) for n in task["number"].split(".")),
        )
    )
    manifest.update(
        tasks=tasks, indexed_at=datetime.now(timezone.utc).isoformat(), index_issues=issues
    )
    html = render_archive(manifest)
    by_year = {}
    for doc in documents:
        key = str(doc.get("year") or "UNKNOWN")
        entry = by_year.setdefault(
            key, {"documents": 0, "unique_papers": 0, "sessions": set(), "formulas": set()}
        )
        entry["documents"] += 1
        entry["unique_papers"] += int(doc["kind"] == "ARKUSZ" and "duplicate_of" not in doc)
        entry["sessions"].add(doc["session"])
        entry["formulas"].add(doc["formula"])
    for entry in by_year.values():
        entry["sessions"] = sorted(entry["sessions"])
        entry["formulas"] = sorted(entry["formulas"])
    coverage = {
        "generated_at": manifest["indexed_at"],
        "document_records": len(documents),
        "unique_pdfs": len(pdf_hashes),
        "tasks": len(tasks),
        "classification": dict(Counter(task["classification_status"] for task in tasks)),
        "topics": dict(Counter(topic for task in tasks for topic in task["topics"])),
        "by_year": dict(sorted(by_year.items())),
        "index_issues": issues,
        "download_failures": manifest.get("failures", []),
        "notice": "Niepełne archiwum publicznych materiałów. Rok i sesja to dane historyczne; zgodność z aktualną podstawą programową wymaga osobnego sprawdzenia. Indeks obejmuje zadania i osobno punktowane podzadania. Tematy są sugestiami; nigdy nie nadaje się VERIFIED ani zatwierdzenia nauczyciela.",
    }
    rows = [
        "# Lokalna biblioteka CKE/OKE",
        "",
        coverage["notice"],
        "",
        f"Dokumenty: {len(documents)}; unikalne PDF: {len(pdf_hashes)}; zadania/podzadania w indeksie: {len(tasks)}.",
        "",
        "[Otwórz przeglądarkę](index.html)",
        "",
        "| Rok | Dokumenty | Unikalne arkusze | Sesje |",
        "|---|---:|---:|---|",
    ]
    for year, entry in sorted(by_year.items()):
        rows.append(
            f"| {year} | {entry['documents']} | {entry['unique_papers']} | {', '.join(entry['sessions'])} |"
        )
    rows += [
        "",
        "## Braki i ograniczenia",
        "",
        "- Nie potwierdzono pełnego pokrycia roczników, terminów, formuł i dostosowań.",
        "- Brak rocznika/sesji w tabeli oznacza brak pobranego dokumentu, a nie brak takiego egzaminu.",
        "- Pełny rejestr nieudanych pobrań: `coverage.json` → `download_failures`.",
        "- Nie wszystkie pliki mają sparowane zasady oceniania.",
        "- Fragmenty tekstu służą wyszukiwaniu; źródłem wzorów i rysunków jest oryginalny PDF.",
        "- Brak odczytu zadań: " + str(len(issues)) + " dokumentów; szczegóły w `coverage.json`.",
        "- Publiczna dostępność źródła nie rozstrzyga praw do dalszej publikacji lub komercyjnego rozpowszechniania.",
        "",
    ]
    _publish(
        root,
        {
            "tasks.json": _encoded(tasks),
            "coverage.json": _encoded(coverage),
            "CZYTAJ.md": "\n".join(rows),
            "manifest.json": _encoded(manifest),
            "index.html": html,
        },
    )
    return coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    result = index_archive(args.root)
    print(
        json.dumps(
            {key: value for key, value in result.items() if key != "download_failures"},
            ensure_ascii=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
