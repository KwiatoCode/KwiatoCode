"""Offline CKE queue. Worker stays disabled without the explicit --enable flag."""
import argparse
import json
from pathlib import Path
import sqlite3

from app.cke.catalog import load_catalog
from app.jobs.queue import Queue, run_one, snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    commands.add_parser("status")
    commands.add_parser("recover")
    enqueue = commands.add_parser("enqueue")
    enqueue.add_argument("--request-id", required=True)
    enqueue.add_argument("--base", type=Path, required=True)
    enqueue.add_argument("--manifest", type=Path, required=True)
    enqueue.add_argument("--pdf-dir", type=Path, required=True)
    worker = commands.add_parser("worker")
    worker.add_argument("--enable", action="store_true")
    worker.add_argument("--max-jobs", type=int, choices=range(1, 101), default=1)
    for command in ("cancel", "retry", "export"):
        sub = commands.add_parser(command)
        sub.add_argument("--id", required=True)
        if command == "export":
            sub.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "worker" and not args.enable:
        print("DISABLED: no queue opened; explicitly enable a bounded offline worker.")
        return
    try:
        if args.command == "init":
            Queue.create(args.queue)
            print("QUEUE CREATED")
            return
        queue = Queue(args.queue)
        if args.command == "enqueue":
            data = snapshot(load_catalog(args.base), load_catalog(args.manifest), args.pdf_dir)
            print(queue.enqueue(args.request_id, data))
        elif args.command == "status":
            print(json.dumps(queue.status(), sort_keys=True))
        elif args.command == "recover":
            print(f"RECOVERED: {queue.recover()}")
        elif args.command == "cancel":
            queue.cancel(args.id)
            print("CANCELLED")
        elif args.command == "retry":
            queue.retry(args.id)
            print("QUEUED")
        elif args.command == "export":
            queue.export(args.id, args.output)
            print("EXPORTED: review the candidate in Git before publishing.")
        elif args.command == "worker":
            failed = False
            for _ in range(args.max_jobs):
                outcome = run_one(queue, enabled=True)
                print(outcome, flush=True)
                failed |= outcome in {"FAILED", "DISCARDED"}
                if outcome == "IDLE":
                    break
            if failed:
                raise SystemExit(1)
    except (OSError, ValueError, sqlite3.Error):
        print("QUEUE FAILED: check command, public inputs, capacity and local queue state.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
