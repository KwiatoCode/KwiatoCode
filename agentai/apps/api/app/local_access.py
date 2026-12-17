"""Single-local-tutor mode. Internal token is NOT a user login/session."""
import hmac
import os
import re
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Header, HTTPException

LOCAL_OWNER_ID = UUID("e465c222-2dfc-4806-a85f-4aeedc96d825")


def local_owner_id() -> UUID:
    if os.environ.get("AGENTAI_LOCAL_TUTOR_MODE") != "1":
        raise HTTPException(503, "Lokalny tryb korepetytora jest wyłączony.")
    return LOCAL_OWNER_ID


def internal_token() -> str:
    path = os.environ.get("AGENTAI_INTERNAL_TOKEN_FILE", "")
    try:
        with Path(path).open("r", encoding="utf-8") as source:
            token = source.read(70).strip()
    except (OSError, UnicodeError):
        raise HTTPException(503, "Brak konfiguracji lokalnego dostępu.") from None
    if not re.fullmatch(r"[a-f0-9]{64}", token):
        raise HTTPException(503, "Nieprawidłowa konfiguracja lokalnego dostępu.")
    return token


def require_local_tutor(
    x_agentai_internal: Annotated[str | None, Header()] = None,
) -> UUID:
    owner = local_owner_id()
    supplied = x_agentai_internal or ""
    if not re.fullmatch(r"[a-f0-9]{64}", supplied):
        raise HTTPException(403, "Brak dostępu do lokalnego modułu.")
    if not hmac.compare_digest(supplied, internal_token()):
        raise HTTPException(403, "Brak dostępu do lokalnego modułu.")
    return owner
