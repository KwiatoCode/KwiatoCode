"""Infrastructure regression; the ORM is tested by tools.test_database."""
import json
import socket
from urllib.error import HTTPError
from urllib.request import urlopen


def read(url: str) -> tuple[int, str]:
    with urlopen(url, timeout=10) as response:
        return response.status, response.read().decode("utf-8")


def main() -> None:
    for url in ["http://api:8000/health", "http://web:3000/api/health"]:
        status, body = read(url)
        if status != 200 or json.loads(body) != {"status": "ok"}:
            raise RuntimeError(f"Invalid health response: {url}")
        print(f"HTTP OK: {url}")
    for path in ["/", "/uczniowie", "/generator", "/materialy", "/ustawienia"]:
        status, body = read(f"http://web:3000{path}")
        if status != 200 or 'lang="pl"' not in body:
            raise RuntimeError(f"Invalid page: {path}")
        if path == "/ustawienia" and "Zażółć gęślą jaźń." not in body:
            raise RuntimeError("Polish characters missing")
        print(f"HTTP OK: {path}")
    try:
        read("http://web:3000/__stage3_missing_page__")
    except HTTPError as error:
        if error.code != 404:
            raise
    else:
        raise RuntimeError("Missing page did not return 404")
    with socket.create_connection(("postgres", 5432), timeout=5):
        print("TCP OK: API container -> postgres:5432 (ORM tested separately)")
    print("Container HTTP, UTF-8, 404 and database TCP checks: OK")


if __name__ == "__main__":
    main()
