"""Isolated HTTP check: missing DB config -> 503. Does not stop the real API/DB."""
import json
import os
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main() -> None:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    environment = {**os.environ, "AGENTAI_DB_PASSWORD_FILE": ""}
    args = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
            "--port", str(port), "--no-access-log"]
    process = subprocess.Popen(args, env=environment, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 15
        while True:
            if process.poll() is not None:
                raise RuntimeError("Isolated API exited early")
            try:
                with urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                    if json.load(response) != {"status": "ok"}:
                        raise RuntimeError("Incorrect isolated liveness")
                break
            except (URLError, TimeoutError):
                if time.monotonic() >= deadline:
                    raise RuntimeError("Isolated API timeout") from None
                time.sleep(0.1)
        try:
            with urlopen(f"http://127.0.0.1:{port}/ready", timeout=5):
                raise RuntimeError("Missing database was reported ready")
        except HTTPError as error:
            if error.code != 503 or json.load(error) != {"status": "unavailable"}:
                raise RuntimeError("Wrong degraded response") from None
        print("HTTP 503 OK: izolowany proces bez konfiguracji bazy; bez zatrzymywania PostgreSQL.")
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == "__main__":
    main()
