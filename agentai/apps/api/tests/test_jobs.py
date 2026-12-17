"""Real durable offline queue tests; all catalogs/PDFs are synthetic temporary inputs."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4

import pytest

from app.cke.catalog import catalog_bytes, load_catalog
from app.cke.models import Catalog, SourceRecord
from app.jobs.queue import LEASE_SECONDS, Queue, candidate, run_one, snapshot


@pytest.fixture
def inputs(tmp_path):
    pdf = b"%PDF-1.4\nsynthetic public fixture\n%%EOF"
    digest = hashlib.sha256(pdf).hexdigest()
    (tmp_path / (digest + ".pdf")).write_bytes(pdf)
    row = SourceRecord.model_validate({**load_catalog().records[0].model_dump(),
                                      "sha256": digest, "size_bytes": len(pdf)})
    return snapshot(Catalog(records=[]), Catalog(records=[row]), tmp_path)


@pytest.fixture
def queue(tmp_path):
    return Queue.create(tmp_path / "queue.sqlite3")


def enqueue(queue, inputs):
    ident = str(uuid4())
    queue.enqueue(ident, inputs)
    return ident


def cli(path, *args):
    return subprocess.run([sys.executable, "-m", "tools.cke_queue", "--queue", str(path), *args],
                          capture_output=True, text=True, timeout=20)


def test_disabled_worker_does_not_open_queue(tmp_path):
    path = tmp_path / "missing" / "queue.sqlite3"
    result = cli(path, "worker")
    assert result.returncode == 0 and "DISABLED" in result.stdout
    assert not path.parent.exists()


def test_disabled_run_never_claims(queue, inputs):
    enqueue(queue, inputs)
    assert run_one(queue) == "DISABLED"
    assert queue.status()[0]["attempts"] == 0


def test_real_cli_roundtrip_and_explicit_export(tmp_path, inputs):
    path = tmp_path / "cli.sqlite3"
    base, manifest = tmp_path / "base.json", tmp_path / "manifest.json"
    base.write_bytes(inputs.base)
    manifest.write_bytes(inputs.manifest)
    ident = str(uuid4())
    assert cli(path, "init").returncode == 0
    result = cli(path, "enqueue", "--request-id", ident, "--base", str(base),
                 "--manifest", str(manifest), "--pdf-dir", str(tmp_path))
    assert result.returncode == 0 and ident in result.stdout
    # Original inputs no longer exist. The worker uses only its durable snapshot.
    for name in inputs.pdfs:
        (tmp_path / (name + ".pdf")).unlink()
    manifest.unlink()
    result = cli(path, "worker", "--enable", "--max-jobs", "2")
    assert result.returncode == 0 and result.stdout.splitlines() == ["SUCCEEDED", "IDLE"]
    status = json.loads(cli(path, "status").stdout)
    assert status[0]["state"] == "SUCCEEDED" and status[0]["attempts"] == 1
    output = tmp_path / "candidate.json"
    assert not output.exists()
    assert cli(path, "export", "--id", ident, "--output", str(output)).returncode == 0
    assert output.read_bytes() == inputs.manifest
    assert cli(path, "export", "--id", ident, "--output", str(output)).returncode == 1
    assert output.read_bytes() == inputs.manifest


def test_duplicate_request_is_idempotent_and_conflict_rejected(queue, inputs):
    ident = enqueue(queue, inputs)
    assert queue.enqueue(ident, inputs) == ident
    changed = replace(inputs, base=inputs.manifest)
    with pytest.raises(ValueError, match="different inputs"):
        queue.enqueue(ident, changed)
    assert len(queue.status()) == 1
    assert run_one(queue, enabled=True) == "SUCCEEDED"
    queue.enqueue(ident, inputs)
    assert run_one(queue, enabled=True) == "IDLE"


def test_changed_pdf_bytes_are_a_different_request(queue, inputs):
    ident = enqueue(queue, inputs)
    changed = replace(inputs, pdfs={key: b"x" * len(data) for key, data in inputs.pdfs.items()})
    with pytest.raises(ValueError, match="different inputs"):
        queue.enqueue(ident, changed)


@pytest.mark.parametrize("invalid", ["../x", "not-a-uuid", "00000000-0000-0000-0000-000000000000"])
def test_request_id_validation(queue, inputs, invalid):
    with pytest.raises(ValueError):
        queue.enqueue(invalid, inputs)
    assert queue.status() == []


def test_two_workers_claim_once(queue, inputs):
    enqueue(queue, inputs)
    with ThreadPoolExecutor(max_workers=2) as executor:
        claims = list(executor.map(lambda _: Queue(queue.path).claim(), range(2)))
    assert sum(value is not None for value in claims) == 1
    assert queue.status()[0]["attempts"] == 1


def test_concurrent_enqueue_same_request_has_one_record(queue, inputs):
    ident = str(uuid4())
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert list(executor.map(lambda _: Queue(queue.path).enqueue(ident, inputs), range(2))) == [ident, ident]
    assert len(queue.status()) == 1


def test_two_process_workers_finish_each_job_once(queue, inputs):
    for _ in range(4):
        enqueue(queue, inputs)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: cli(queue.path, "worker", "--enable", "--max-jobs", "10"), range(2)))
    assert all(result.returncode == 0 for result in results)
    assert len(queue.status()) == 4
    assert all(row["state"] == "SUCCEEDED" and row["attempts"] == 1 for row in queue.status())


def test_cancel_running_fences_late_worker(queue, inputs, tmp_path):
    ident = enqueue(queue, inputs)
    _, token, data = queue.claim()
    queue.cancel(ident)
    queue.cancel(ident)
    assert not queue.finish(ident, token, candidate(data))
    assert queue.status()[0]["state"] == "CANCELLED"
    with pytest.raises(ValueError):
        queue.export(ident, tmp_path / "result.json")
    with pytest.raises(ValueError):
        queue.retry(ident)


def test_cancel_queued_never_executes(queue, inputs):
    queue.cancel(enqueue(queue, inputs))
    assert run_one(queue, enabled=True) == "IDLE"
    assert queue.status()[0]["attempts"] == 0


def test_completed_job_cannot_be_cancelled_or_retried(queue, inputs):
    ident = enqueue(queue, inputs)
    run_one(queue, enabled=True)
    with pytest.raises(ValueError):
        queue.cancel(ident)
    with pytest.raises(ValueError):
        queue.retry(ident)


def test_failed_validation_bounded_manual_retries(queue, inputs, tmp_path):
    corrupted = replace(inputs, pdfs={key: b"x" * len(value) for key, value in inputs.pdfs.items()})
    ident = enqueue(queue, corrupted)
    for attempt in range(1, 4):
        assert run_one(queue, enabled=True) == "FAILED"
        assert queue.status()[0]["attempts"] == attempt
        assert queue.status()[0]["error"] == "INVALID_INPUT"
        assert run_one(queue, enabled=True) == "IDLE"  # no automatic retry
        if attempt < 3:
            queue.retry(ident)
    with pytest.raises(ValueError):
        queue.retry(ident)
    with pytest.raises(ValueError):
        queue.export(ident, tmp_path / "result.json")
    assert not (tmp_path / "result.json").exists()


def test_timeout_recovery_and_stale_token_fencing(queue, inputs):
    ident = enqueue(queue, inputs)
    _, stale, data = queue.claim(now=100)
    assert queue.recover(now=100 + LEASE_SECONDS - 1) == 0
    assert not queue.finish(ident, stale, candidate(data), now=100 + LEASE_SECONDS)
    assert queue.recover(now=100 + LEASE_SECONDS) == 1
    assert queue.status()[0]["error"] == "INTERRUPTED"
    queue.retry(ident)
    _, fresh, _ = queue.claim(now=500)
    assert stale != fresh
    assert not queue.finish(ident, stale, candidate(data), now=501)
    assert queue.finish(ident, fresh, candidate(data), now=501)


def test_killed_process_leaves_durable_recoverable_claim(queue, inputs):
    enqueue(queue, inputs)
    program = (
        "import os,sys; from pathlib import Path; from app.jobs.queue import Queue; "
        "q=Queue(Path(sys.argv[1])); assert q.claim(now=1) is not None; os._exit(23)"
    )
    result = subprocess.run([sys.executable, "-c", program, str(queue.path)], timeout=20)
    assert result.returncode == 23
    reopened = Queue(queue.path)
    assert reopened.status()[0]["state"] == "RUNNING"
    # A worker recovers stale claims, but does not silently requeue them.
    assert run_one(reopened, enabled=True) == "IDLE"
    assert reopened.status()[0]["state"] == "FAILED"
    assert reopened.status()[0]["error"] == "INTERRUPTED"


def test_fifo_and_unknown_ids(queue, inputs):
    first, second = enqueue(queue, inputs), enqueue(queue, inputs)
    assert queue.claim()[0] == first
    assert queue.claim()[0] == second
    with pytest.raises(ValueError):
        queue.cancel(str(uuid4()))
    with pytest.raises(ValueError):
        queue.retry(str(uuid4()))


def test_invalid_revision_does_not_publish(queue, inputs):
    row = Catalog.model_validate_json(inputs.manifest).records[0]
    changed = row.model_copy(update={"title": "Zmieniony tytul"})
    data = replace(inputs, base=inputs.manifest, manifest=catalog_bytes(Catalog(records=[changed])))
    enqueue(queue, data)
    assert run_one(queue, enabled=True) == "FAILED"


def test_snapshot_rejects_symlink_size_and_oversize(tmp_path, inputs, monkeypatch):
    incoming = Catalog.model_validate_json(inputs.manifest)
    key = next(iter(inputs.pdfs))
    pdf = tmp_path / (key + ".pdf")
    pdf.unlink()
    target = tmp_path / "target.pdf"
    target.write_bytes(inputs.pdfs[key])
    pdf.symlink_to(target)
    with pytest.raises(ValueError, match="regular public PDF"):
        snapshot(Catalog(records=[]), incoming, tmp_path)
    pdf.unlink()
    pdf.write_bytes(b"x")
    with pytest.raises(ValueError, match="size differs"):
        snapshot(Catalog(records=[]), incoming, tmp_path)
    pdf.write_bytes(inputs.pdfs[key])
    monkeypatch.setattr("app.jobs.queue.MAX_JOB_BYTES", 1)
    with pytest.raises(ValueError, match="too large"):
        snapshot(Catalog(records=[]), incoming, tmp_path)


def test_queue_capacity_is_atomic(queue, inputs, monkeypatch):
    monkeypatch.setattr("app.jobs.queue.MAX_JOBS", 1)
    ident = enqueue(queue, inputs)
    with pytest.raises(ValueError, match="capacity"):
        enqueue(queue, inputs)
    assert queue.enqueue(ident, inputs) == ident
    assert len(queue.status()) == 1


def test_queue_byte_and_job_byte_limits(queue, inputs, monkeypatch):
    monkeypatch.setattr("app.jobs.queue.MAX_QUEUE_BYTES", inputs.size - 1)
    with pytest.raises(ValueError, match="capacity"):
        enqueue(queue, inputs)
    monkeypatch.setattr("app.jobs.queue.MAX_JOB_BYTES", inputs.size - 1)
    with pytest.raises(ValueError, match="too large"):
        enqueue(queue, inputs)
    assert queue.status() == []


def test_existing_unknown_or_symlink_queue_not_overwritten(tmp_path, queue):
    before = queue.path.read_bytes()
    with pytest.raises(FileExistsError):
        Queue.create(queue.path)
    assert queue.path.read_bytes() == before
    path = tmp_path / "foreign.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE foreign_data(value TEXT)")
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Unsupported"):
        Queue(path)
    assert path.read_bytes() == before
    linked = tmp_path / "linked.sqlite3"
    linked.symlink_to(queue.path)
    with pytest.raises(ValueError):
        Queue(linked)


def test_no_application_db_ai_network_or_implicit_publication(queue, inputs, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden application side effect")
    monkeypatch.setattr("app.db.engine.get_engine", forbidden)
    monkeypatch.setattr("app.ai_live.execution.send_response", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
    catalog_path = Path("app/cke/catalog.json")
    before = catalog_path.read_bytes()
    enqueue(queue, inputs)
    assert run_one(queue, enabled=True) == "SUCCEEDED"
    assert before == catalog_path.read_bytes()


def test_cli_failure_is_nonzero_and_does_not_echo_private_error(tmp_path):
    result = cli(tmp_path / "do-not-echo-this-name.sqlite3", "status")
    assert result.returncode == 1 and "QUEUE FAILED" in result.stdout
    assert "do-not-echo" not in result.stdout + result.stderr
    assert not (tmp_path / "do-not-echo-this-name.sqlite3").exists()


def test_cli_invalid_job_fails_nonzero(queue, inputs):
    enqueue(queue, replace(inputs, pdfs={key: b"x" for key in inputs.pdfs}))
    result = cli(queue.path, "worker", "--enable")
    assert result.returncode == 1 and "FAILED" in result.stdout


def test_status_does_not_leak_inputs(queue, inputs):
    enqueue(queue, inputs)
    serialized = json.dumps(queue.status())
    assert "source_url" not in serialized and "PDF" not in serialized and "title" not in serialized


def test_crash_while_transaction_open_rolls_back(queue, inputs):
    enqueue(queue, inputs)
    program = (
        "import sqlite3,sys,os; c=sqlite3.connect(sys.argv[1]); c.execute('BEGIN IMMEDIATE'); "
        "c.execute(\"UPDATE jobs SET state='CANCELLED'\"); os._exit(24)"
    )
    result = subprocess.run([sys.executable, "-c", program, str(queue.path)], timeout=20)
    assert result.returncode == 24
    assert Queue(queue.path).status()[0]["state"] == "QUEUED"


def test_snapshot_empty_manifest_rejected(tmp_path):
    with pytest.raises(ValueError, match="Empty"):
        snapshot(Catalog(records=[]), Catalog(records=[]), tmp_path)
