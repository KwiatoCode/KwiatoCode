"""HTTP-only edition probes, no browser or hidden synthetic answers in logs."""
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def html_call(path: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], str]:
    defaults = {"Host": "127.0.0.1:3000", "Origin": "http://127.0.0.1:3000"}
    defaults.update(headers or {})
    request = Request("http://web:3000" + path, headers=defaults)
    try:
        with urlopen(request, timeout=20) as response:
            return response.status, dict(response.headers.items()), response.read().decode("utf-8")
    except HTTPError as error:
        return error.code, dict(error.headers.items()), error.read().decode("utf-8")


def header(headers: dict[str, str], name: str) -> str:
    return next((v for k, v in headers.items() if k.lower() == name.lower()), "")
