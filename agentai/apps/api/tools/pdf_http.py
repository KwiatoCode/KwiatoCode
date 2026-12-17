"""Binary HTTP helper; never decode PDF bytes as text in Windows PowerShell."""
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def pdf_call(path: str, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes]:
    defaults = {"Host": "127.0.0.1:3000", "Origin": "http://127.0.0.1:3000"}
    defaults.update(headers or {})
    request = Request("http://web:3000" + path, headers=defaults)
    try:
        with urlopen(request, timeout=60) as response:
            data = response.read(6_000_001)
            return response.status, dict(response.headers.items()), data
    except HTTPError as error:
        return error.code, dict(error.headers.items()), error.read(64000)
