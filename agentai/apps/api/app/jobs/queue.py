"""Explicit offline CKE jobs. Separate SQLite spool, no application DB or AI imports."""
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sqlite3
import time
from uuid import UUID, uuid4

from app.cke.catalog import catalog_bytes
from app.cke.importing import merge_metadata, verify_pdf_data
from app.cke.models import Catalog

MAX_JOB_BYTES = 100_000_000
MAX_QUEUE_BYTES = 500_000_000
MAX_JOBS = 100
LEASE_SECONDS = 300
MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class Snapshot:
    base: bytes
    manifest: bytes
    pdfs: dict[str, bytes]

    @property
    def size(self) -> int:
        return len(self.base) + len(self.manifest) + sum(map(len, self.pdfs.values()))

    @property
    def fingerprint(self) -> str:
        parts = [hashlib.sha256(self.base).hexdigest(), hashlib.sha256(self.manifest).hexdigest()]
        parts.extend(key + hashlib.sha256(value).hexdigest() for key, value in sorted(self.pdfs.items()))
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def snapshot(base: Catalog, incoming: Catalog, directory: Path) -> Snapshot:
    """Freeze bounded public inputs; expensive content verification belongs to the worker."""
    root = directory.resolve(strict=True)
    base_bytes, manifest_bytes = catalog_bytes(base), catalog_bytes(incoming)
    if not incoming.records or max(len(base_bytes), len(manifest_bytes)) > 4_000_000:
        raise ValueError("Empty or oversized catalog")
    pdfs: dict[str, bytes] = {}
    size = len(base_bytes) + len(manifest_bytes)
    for row in incoming.records:
        if row.sha256 in pdfs:
            continue
        path = root / (row.sha256 + ".pdf")
        if path.is_symlink() or path.resolve(strict=True).parent != root or not path.is_file():
            raise ValueError("Expected a regular public PDF")
        # Stop before reading if metadata already exceeds the per-job bound.
        if size + row.size_bytes > MAX_JOB_BYTES:
            raise ValueError("Job is too large")
        with path.open("rb") as stream:
            data = stream.read(min(20_000_001, row.size_bytes + 1))
        if len(data) != row.size_bytes:
            raise ValueError("PDF size differs")
        pdfs[row.sha256] = data
        size += len(data)
    return Snapshot(base_bytes, manifest_bytes, pdfs)


def candidate(data: Snapshot) -> bytes:
    base = Catalog.model_validate_json(data.base)
    incoming = Catalog.model_validate_json(data.manifest)
    for row in incoming.records:
        verify_pdf_data(data.pdfs[row.sha256], row.sha256, row.size_bytes)
    result = catalog_bytes(merge_metadata(base, incoming))
    if len(result) > 4_000_000:
        raise ValueError("Result is too large")
    return result


def job_id(value: str) -> str:
    parsed = UUID(value)
    if str(parsed) != value or parsed.version != 4:
        raise ValueError("Expected a canonical UUID4 request ID")
    return value


class Queue:
    def __init__(self, path: Path):
        if path.is_symlink() or not path.is_file():
            raise ValueError("Initialize a separate local queue first")
        self.path = path.resolve(strict=True)
        with self.connection() as connection:
            if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise ValueError("Unsupported queue schema")

    @classmethod
    def create(cls, path: Path) -> "Queue":
        # Exclusive creation: never initialize or modify an existing database.
        with path.open("xb"):
            pass
        connection = sqlite3.connect(path)
        try:
            connection.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE jobs (
                    id TEXT PRIMARY KEY, created INTEGER NOT NULL, fingerprint TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')),
                    attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
                    token TEXT, lease INTEGER, error TEXT, result BLOB,
                    base BLOB NOT NULL, manifest BLOB NOT NULL, size INTEGER NOT NULL
                );
                CREATE TABLE pdfs (
                    job_id TEXT NOT NULL REFERENCES jobs(id), sha256 TEXT NOT NULL, data BLOB NOT NULL,
                    PRIMARY KEY(job_id, sha256)
                );
                PRAGMA user_version=1;
                COMMIT;
            """)
        finally:
            connection.close()
        return cls(path)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            # Serializes short state transitions; PDF work is outside this transaction.
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def enqueue(self, ident: str, data: Snapshot) -> str:
        job_id(ident)
        if data.size > MAX_JOB_BYTES:
            raise ValueError("Job is too large")
        fingerprint = data.fingerprint
        with self.connection() as connection:
            old = connection.execute("SELECT fingerprint FROM jobs WHERE id=?", (ident,)).fetchone()
            if old is not None:
                if old[0] != fingerprint:
                    raise ValueError("Request ID already used for different inputs")
                return ident
            count, size = connection.execute("SELECT count(*),coalesce(sum(size),0) FROM jobs").fetchone()
            if count >= MAX_JOBS or size + data.size > MAX_QUEUE_BYTES:
                raise ValueError("Queue capacity reached; archive it and initialize a new queue")
            connection.execute(
                "INSERT INTO jobs(id,created,fingerprint,state,base,manifest,size) VALUES(?,?,?,'QUEUED',?,?,?)",
                (ident, time.time_ns(), fingerprint, data.base, data.manifest, data.size),
            )
            connection.executemany("INSERT INTO pdfs VALUES(?,?,?)",
                                   [(ident, key, value) for key, value in data.pdfs.items()])
        return ident

    def status(self) -> list[dict[str, object]]:
        with self.connection() as connection:
            return [dict(row) for row in connection.execute(
                "SELECT id,state,attempts,error,lease FROM jobs ORDER BY created,id"
            )]

    def recover(self, now: int | None = None) -> int:
        now = int(time.time()) if now is None else now
        with self.connection() as connection:
            return connection.execute(
                "UPDATE jobs SET state='FAILED',error='INTERRUPTED',token=NULL,lease=NULL "
                "WHERE state='RUNNING' AND lease<=?", (now,),
            ).rowcount

    def claim(self, now: int | None = None) -> tuple[str, str, Snapshot] | None:
        now = int(time.time()) if now is None else now
        self.recover(now)
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM jobs WHERE state='QUEUED' AND attempts<3 ORDER BY created,id LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            token = str(uuid4())
            connection.execute(
                "UPDATE jobs SET state='RUNNING',attempts=attempts+1,token=?,lease=?,error=NULL WHERE id=?",
                (token, now + LEASE_SECONDS, row["id"]),
            )
            pdfs = dict(connection.execute("SELECT sha256,data FROM pdfs WHERE job_id=?", (row["id"],)))
            return row["id"], token, Snapshot(row["base"], row["manifest"], pdfs)

    def finish(self, ident: str, token: str, result: bytes | None, now: int | None = None) -> bool:
        now = int(time.time()) if now is None else now
        if result is not None and len(result) > 4_000_000:
            raise ValueError("Result is too large")
        with self.connection() as connection:
            return connection.execute(
                "UPDATE jobs SET state=?,result=?,error=?,token=NULL,lease=NULL "
                "WHERE id=? AND token=? AND state='RUNNING' AND lease>?",
                ("SUCCEEDED" if result is not None else "FAILED", result,
                 None if result is not None else "INVALID_INPUT", ident, token, now),
            ).rowcount == 1

    def cancel(self, ident: str) -> None:
        job_id(ident)
        with self.connection() as connection:
            row = connection.execute("SELECT state FROM jobs WHERE id=?", (ident,)).fetchone()
            if row is None or row[0] == "SUCCEEDED":
                raise ValueError("Job not found or already completed")
            connection.execute(
                "UPDATE jobs SET state='CANCELLED',token=NULL,lease=NULL,error=NULL WHERE id=?", (ident,),
            )

    def retry(self, ident: str) -> None:
        job_id(ident)
        with self.connection() as connection:
            changed = connection.execute(
                "UPDATE jobs SET state='QUEUED',error=NULL WHERE id=? AND state='FAILED' AND attempts<3",
                (ident,),
            ).rowcount
            if changed != 1:
                raise ValueError("Retry requires a failed job with fewer than three attempts")

    def export(self, ident: str, output: Path) -> None:
        job_id(ident)
        with self.connection() as connection:
            row = connection.execute(
                "SELECT result FROM jobs WHERE id=? AND state='SUCCEEDED'", (ident,),
            ).fetchone()
            if row is None:
                raise ValueError("No successful result")
            data = bytes(row[0])
        # Export is a separate explicit step and never replaces the shipped catalog.
        with output.open("xb") as stream:
            stream.write(data)


def run_one(queue: Queue, *, enabled: bool = False) -> str:
    if not enabled:
        return "DISABLED"
    claimed = queue.claim()
    if claimed is None:
        return "IDLE"
    ident, token, data = claimed
    try:
        result = candidate(data)
    except (ValueError, KeyError):
        result = None
    committed = queue.finish(ident, token, result)
    if not committed:
        return "DISCARDED"
    return "SUCCEEDED" if result is not None else "FAILED"
