"""Bounded local archive of publicly linked official CKE/OKE PDFs.

Never contacts the application database or an AI provider. PDF bytes remain
outside Git; provenance, failures and uncertain classification remain visible.
"""

from __future__ import annotations
import argparse
from collections import deque
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
import os
import tempfile
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

OFFICIAL_HOSTS = frozenset(
    {
        "cke.gov.pl",
        "www.cke.gov.pl",
        "bip.cke.gov.pl",
        "egzaminy.gov.pl",
        "cke.edu.pl",
        "www.cke.edu.pl",
        "oke.wroc.pl",
        "www.oke.wroc.pl",
        "oke.lomza.pl",
        "www.oke.lomza.pl",
        "oke.waw.pl",
        "www.oke.waw.pl",
        "oke.krakow.pl",
        "www.oke.krakow.pl",
        "oke.poznan.pl",
        "www.oke.poznan.pl",
        "oke.jaworzno.pl",
        "www.oke.jaworzno.pl",
        "oke.gda.pl",
        "www.oke.gda.pl",
    }
)
AGENT = "AgentAI-CKE-Library/1.0"
PDF_LIMIT = 20_000_000
PAGE_LIMIT = 3_000_000
CANDIDATE_LIMIT = 2000
TOTAL_PDF_LIMIT = 2_000_000_000


def official_url(url: str) -> str:
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in OFFICIAL_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
        or parsed.fragment
        or any(c in url for c in ("\r", "\n", "\\"))
        or ".." in unquote(unquote(parsed.path)).split("/")
        or any(ord(c) < 32 or ord(c) == 127 or c == "\\" for c in unquote(unquote(url)))
    ):
        raise ValueError("Unsupported public source URL")
    return url


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, official_url(newurl))


class Fetcher:
    def __init__(self, root: Path):
        self.root = root
        self.opener = build_opener(OfficialRedirect())
        self.last = {}
        self.robots = {}
        (root / "http-cache").mkdir(parents=True, exist_ok=True)
        self.events = []

    def _read_once(self, url, limit):
        official_url(url)
        host = urlsplit(url).hostname
        pause = max(0, 1.0 - (time.monotonic() - self.last.get(host, 0)))
        if pause:
            time.sleep(pause)
        self.last[host] = time.monotonic()
        with self.opener.open(
            Request(
                url,
                headers={
                    "User-Agent": AGENT,
                    "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.5",
                },
            ),
            timeout=25,
        ) as response:
            official_url(response.url)
            if int(response.headers.get("Content-Length", "0")) > limit:
                raise ValueError("Source exceeds size limit")
            raw = response.read(limit + 1)
            if len(raw) > limit:
                raise ValueError("Source exceeds size limit")
            return raw, response.url, response.headers.get_content_type()

    def _read(self, url, limit):
        for attempt in range(3):
            try:
                return self._read_once(url, limit)
            except HTTPError as error:
                if error.code not in (429, 502, 503, 504) or attempt == 2:
                    raise
                delay = error.headers.get("Retry-After", "2")
                if not delay.isdigit() or int(delay) > 30:
                    raise
                time.sleep(max(2, int(delay)))
            except (ConnectionError, TimeoutError, URLError):
                if attempt == 2:
                    raise
                time.sleep(2)
        raise RuntimeError("Unreachable retry state")

    def _allowed(self, url):
        origin = "https://" + urlsplit(url).netloc
        if origin not in self.robots:
            parser = RobotFileParser()
            parser.set_url(origin + "/robots.txt")
            try:
                raw, _, _ = self._read(origin + "/robots.txt", 100000)
                parser.parse(raw.decode("utf-8", errors="replace").splitlines())
            except HTTPError as error:
                if error.code in (401, 403):
                    parser.disallow_all = True
                elif 400 <= error.code < 500:
                    parser.allow_all = True
                else:
                    raise
            self.robots[origin] = parser
        if not self.robots[origin].can_fetch(AGENT, url):
            raise ValueError("Source robots.txt disallows retrieval")

    def page(self, url):
        official_url(url)
        key = sha256(url.encode()).hexdigest()
        path = self.root / "http-cache" / f"{key}.html"
        if path.exists():
            return path.read_text(encoding="utf-8")
        self._allowed(url)
        raw, final, kind = self._read(url, PAGE_LIMIT)
        if kind not in ("text/html", "application/xhtml+xml"):
            raise ValueError("Expected public HTML index")
        text = raw.decode("utf-8")
        path.write_text(text, encoding="utf-8")
        self.events.append(
            {"url": url, "final_url": final, "status": "DOWNLOADED", "bytes": len(raw)}
        )
        return text

    def pdf(self, url):
        official_url(url)
        self._allowed(url)
        raw, final, kind = self._read(url, PDF_LIMIT)
        official_url(final)
        if len(raw) > PDF_LIMIT:
            raise ValueError("Source exceeds size limit")
        if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-4096:]:
            raise ValueError("Not a complete PDF")
        digest = sha256(raw).hexdigest()
        record = {"sha256": digest, "relative_path": f"pdf/{digest}.pdf"}
        path = _local_pdf_path(self.root, record)
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            _check_cached_pdf(self.root, record)
        else:
            current_size = _archive_bytes(self.root)
            if current_size + len(raw) > TOTAL_PDF_LIMIT:
                raise ValueError("Archive exceeds total PDF size limit")
            with path.open("xb") as target:
                target.write(raw)
        return dict(
            **record,
            size_bytes=len(raw),
            final_url=final,
            content_type=kind,
        )


class PortalParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = []
        self.next_urls = []
        self.hidden = {}
        self.depth = 0
        self.group = None
        self.group_depth = 0
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section":
            self.depth += 1
        if tag == "section" and "data-document-group" in a:
            self.group = {"title": "", "files": []}
            self.group_depth = self.depth
        if tag == "h4" and self.group is not None:
            self.in_title = True
        if tag == "a":
            if "session-control--next" in a.get("class", ""):
                self.next_urls.append(a.get("href", ""))
            if self.group is not None and "document-files__file" in a.get("class", "").split():
                self.group["files"].append(
                    {"url": a.get("href", ""), "label": a.get("aria-label", "")}
                )
        if tag == "input" and a.get("name") in ("formula", "exam_session"):
            self.hidden[a["name"]] = a.get("value", "")

    def handle_data(self, data):
        if self.in_title and self.group is not None:
            self.group["title"] += data

    def handle_endtag(self, tag):
        if tag == "h4":
            self.in_title = False
        if tag == "section":
            if self.group is not None and self.group_depth == self.depth:
                self.group["title"] = " ".join(self.group["title"].split())
                self.groups.append(self.group)
                self.group = None
            self.depth -= 1


def portal_records(html, url):
    parser = PortalParser()
    parser.feed(html)
    query = parse_qs(urlsplit(url).query)
    formula = parser.hidden.get("formula", query.get("formula", [""])[0]).removeprefix("F")
    session = parser.hidden.get("exam_session", query.get("exam_session", [""])[0])
    matched = re.fullmatch(r"(20\d{2})-(.+)", session)
    if not matched:
        raise ValueError("Index does not identify its actual session")
    year = int(matched[1])
    month = matched[2]
    result = []
    excluded = []
    for group in parser.groups:
        if "matematyka" not in group["title"].casefold():
            continue
        files = group["files"]
        scoring = [
            file["url"]
            for file in files
            if re.search(r"zasady|kryteria|schemat|klucz", file["label"], re.I)
        ]
        pair = (
            "pair-"
            + sha256(
                (scoring[0] if len(scoring) == 1 else url + "|" + group["title"]).encode()
            ).hexdigest()[:20]
        )
        for file in files:
            source = file["url"]
            if source.startswith("http://"):
                source = "https://" + source[len("http://") :]
            label = file["label"]
            if not re.search(r"arkusz|zasady|kryteria|schemat|klucz", label, re.I):
                continue
            if not source.lower().endswith(".pdf"):
                excluded.append({"url": source, "reason": "NON_PDF", "landing_url": url})
                continue
            if not re.search(r"matematyka|/(?:MMA|EMA)[A-Z0-9_-]*", source, re.I):
                excluded.append(
                    {"url": source, "reason": "SUBJECT_CODE_CONFLICT", "landing_url": url}
                )
                continue
            level = (
                "BASIC"
                if "podstawowy" in group["title"].casefold()
                else "EXTENDED"
                if "rozszerzony" in group["title"].casefold()
                else "UNKNOWN"
            )
            kind = (
                "ZASADY" if re.search(r"zasady|kryteria|schemat|klucz", label, re.I) else "ARKUSZ"
            )
            try:
                official_url(source)
            except ValueError:
                excluded.append({"url": source, "reason": "INVALID_SOURCE_URL", "landing_url": url})
                continue
            result.append(
                dict(
                    id="cke-" + sha256(source.encode()).hexdigest()[:20],
                    title=group["title"] + " - " + kind,
                    year=year,
                    session=month,
                    formula=formula,
                    level=level,
                    kind=kind,
                    source_url=official_url(source),
                    landing_url=official_url(url),
                    pair_id=pair,
                    source_agency="CKE",
                    metadata_status="REQUIRES_REVIEW",
                    metadata_warnings=[],
                )
            )
    return result, parser.next_urls, excluded


def discover(root: Path, levels: list[str]):
    fetcher = Fetcher(root)
    records = {}
    seen = set()
    errors = []
    excluded = []
    pages = []
    pending = deque(
        "https://egzaminy.gov.pl/cke/materialy-egzaminacyjne/egzamin-maturalny?"
        + urlencode(
            dict(
                exam="egzamin-maturalny",
                formula=formula,
                subject="Matematyka",
                level=level,
                per_page=20,
            )
        )
        for formula in ("F2023", "F2015")
        for level in levels
    )
    while pending and len(seen) < 100:
        url = pending.popleft()
        if url in seen:
            continue
        seen.add(url)
        try:
            html = fetcher.page(url)
            found, following, omitted = portal_records(html, url)
            for row in found:
                records.setdefault(row["source_url"], row)
            pages.append({"url": url, "documents": len(found)})
            excluded.extend(omitted)
            for follow in following:
                official_url(follow)
                if urlsplit(follow).hostname == "egzaminy.gov.pl" and follow not in seen:
                    pending.append(follow)
            print(
                json.dumps(
                    {"phase": "discover", "page": len(seen), "documents": len(records), "url": url}
                ),
                flush=True,
            )
        except (OSError, ValueError, URLError) as error:
            errors.append({"url": url, "error": type(error).__name__, "detail": str(error)[:300]})
            print(
                json.dumps({"phase": "discover", "error": type(error).__name__, "url": url}),
                flush=True,
            )
    data = {
        "candidates": list(records.values()),
        "pages": pages,
        "errors": errors,
        "excluded": excluded,
        "remaining_pages": list(pending),
    }
    (root / "discovery.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return data


def _local_pdf_path(root: Path, record: dict) -> Path:
    digest = record.get("sha256")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise ValueError("Invalid archived PDF checksum")
    relative = record.get("relative_path")
    if relative != f"pdf/{digest}.pdf":
        raise ValueError("Archived PDF path must be pdf/<SHA256>.pdf")
    root = root.resolve()
    folder = root / "pdf"
    path = folder / f"{digest}.pdf"
    if (
        folder.is_symlink()
        or folder.resolve() != folder
        or path.is_symlink()
        or path.resolve().parent != folder
    ):
        raise ValueError("Archived PDF path cannot leave its dedicated folder")
    return path


def _archive_bytes(root: Path) -> int:
    folder = root.resolve() / "pdf"
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError("PDF folder cannot be a symbolic link")
    if not folder.exists():
        return 0
    total = 0
    for path in folder.iterdir():
        if path.is_symlink() or not path.is_file():
            raise ValueError("PDF archive must contain regular files only")
        total += path.stat().st_size
        if total > TOTAL_PDF_LIMIT:
            raise ValueError("Archive exceeds total PDF size limit")
    return total


def _check_cached_pdf(root: Path, record: dict) -> None:
    path = _local_pdf_path(root, record)
    if not path.is_file() or path.stat().st_size > PDF_LIMIT:
        raise ValueError("Previously archived PDF missing or exceeds size limit")
    raw = path.read_bytes()
    if (
        sha256(raw).hexdigest() != record["sha256"]
        or not raw.startswith(b"%PDF-")
        or b"%%EOF" not in raw[-4096:]
    ):
        raise ValueError("Previously archived PDF changed; manual investigation required")


def _atomic_manifest(path: Path, data: dict) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix="manifest-",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def collect(root: Path, candidates: list[dict]):
    if len(candidates) > CANDIDATE_LIMIT:
        raise ValueError(f"At most {CANDIDATE_LIMIT} PDF candidates are allowed per collection")
    root.mkdir(parents=True, exist_ok=True)
    manifest_path = root / "manifest.json"
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        previous = {"documents": [], "tasks": []}
    documents = {}
    id_sources = {}
    for row in previous["documents"]:
        source, identifier = row.get("source_url"), row.get("id")
        if not isinstance(source, str) or not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("Existing manifest has a missing source URL or document id")
        if source in documents or (identifier in id_sources and id_sources[identifier] != source):
            raise ValueError("Existing manifest has conflicting document ids or source URLs")
        documents[source] = row
        id_sources[identifier] = source
    failures = list(previous.get("failures", []))
    _archive_bytes(root)
    fetcher = Fetcher(root)

    def write_manifest():
        data = {
            **previous,
            "schema_version": "cke-archive-v1",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "documents": list(documents.values()),
            "tasks": previous.get("tasks", []),
            "failures": failures,
            "scope": "Publiczne arkusze wskazane w odnalezionych oficjalnych indeksach. Brak gwarancji kompletności wszystkich roczników i sesji.",
        }
        _atomic_manifest(manifest_path, data)

    for index, row in enumerate(candidates, 1):
        source = row.get("source_url", "") if isinstance(row, dict) else ""
        try:
            if not isinstance(row, dict):
                raise ValueError("Candidate must be an object")
            if not isinstance(source, str) or not source:
                raise ValueError("Candidate source_url must be a nonempty URL")
            source = official_url(source)
            identifier = row.get("id")
            if not isinstance(identifier, str) or not identifier.strip():
                raise ValueError("Candidate id must be a nonempty string")
            if identifier in id_sources and id_sources[identifier] != source:
                raise ValueError("Candidate id is already assigned to another source URL")
            if source in documents and documents[source]["id"] != identifier:
                raise ValueError("Source URL is already assigned to another document id")
            id_sources[identifier] = source
            if source in documents:
                _check_cached_pdf(root, documents[source])
            else:
                details = fetcher.pdf(source)
                _check_cached_pdf(root, details)
                _archive_bytes(root)
                documents[source] = {
                    **row,
                    **details,
                    "retrieved_on": datetime.now(timezone.utc).date().isoformat(),
                    "metadata_status": "REQUIRES_REVIEW",
                }
                print(
                    json.dumps(
                        {
                            "phase": "pdf",
                            "done": index,
                            "total": len(candidates),
                            "documents": len(documents),
                            "id": identifier,
                        }
                    ),
                    flush=True,
                )
            # A verified local copy or a successful retry resolves only this URL.
            failures[:] = [
                failure
                for failure in failures
                if str(failure.get("url", "")).replace("http://", "https://", 1) != source
            ]
        except (OSError, ValueError, URLError) as error:
            failures[:] = [
                failure
                for failure in failures
                if str(failure.get("url", "")).replace("http://", "https://", 1) != source
            ]
            failures.append(
                {
                    "url": source if isinstance(source, str) else "",
                    "landing_url": row.get("landing_url") if isinstance(row, dict) else None,
                    "error": type(error).__name__,
                    "detail": str(error)[:300],
                }
            )
            print(
                json.dumps({"phase": "pdf", "error": type(error).__name__, "url": source}),
                flush=True,
            )
        finally:
            write_manifest()
    if not candidates:
        write_manifest()
    return list(documents.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    discovery = commands.add_parser("discover")
    discovery.add_argument("--extended", action="store_true")
    collection = commands.add_parser("collect")
    collection.add_argument("--candidates", type=Path, action="append", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if args.command == "discover":
        discover(root, ["PP", "PR"] if args.extended else ["PP"])
    else:
        rows = []
        for path in args.candidates:
            data = json.loads(path.read_text(encoding="utf-8"))
            rows.extend(data["candidates"] if isinstance(data, dict) else data)
        collect(root, rows)


if __name__ == "__main__":
    main()
