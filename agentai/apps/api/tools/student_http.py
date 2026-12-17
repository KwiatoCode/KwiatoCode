"""HTTP test helpers. Never print request bodies, secrets or real profiles."""
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def call(path: str, body: dict[str, object] | None = None,
         headers: dict[str, str] | None = None, base: str = "http://web:3000") -> tuple[int, object]:
    defaults = {"Host": "127.0.0.1:3000", "Origin": "http://127.0.0.1:3000",
                "Content-Type": "application/json"}
    if headers:
        defaults.update(headers)
    request = Request(base + path, data=None if body is None else json.dumps(body).encode(),
                      headers=defaults, method="GET" if body is None else "POST")
    try:
        with urlopen(request, timeout=15) as response:
            if response.headers.get("Cache-Control") != "no-store":
                raise RuntimeError("Missing no-store")
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)
