import os
from urllib.parse import urlsplit
from fastapi import HTTPException

COOKIE = "__Host-agentai_session"


def internet_mode() -> bool:
    mode = os.environ.get("AGENTAI_ACCESS_MODE", "local")
    if mode not in {"local", "internet"}:
        raise HTTPException(503, "Nieprawidłowy tryb dostępu.")
    return mode == "internet"


def public_origin() -> str:
    value = os.environ.get("AGENTAI_PUBLIC_ORIGIN", "")
    try:
        parsed = urlsplit(value)
        if (parsed.scheme == "https" and parsed.hostname and not parsed.username
                and not parsed.password and parsed.path == "" and not parsed.query
                and not parsed.fragment and parsed.port in {None, 443}
                and value == f"https://{parsed.netloc}" and parsed.hostname not in {"localhost", "127.0.0.1"}):
            return value
    except ValueError:
        pass
    raise HTTPException(503, "Ustaw dokładny publiczny adres HTTPS.")
