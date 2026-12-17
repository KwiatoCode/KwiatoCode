import os
import re
from pathlib import Path

from sqlalchemy import URL


class DatabaseConfigurationError(RuntimeError):
    pass


def database_url() -> URL:
    container = os.environ.get("AGENTAI_CONTAINER_MODE") == "1"
    host = os.environ.get("AGENTAI_DB_HOST", "postgres" if container else "127.0.0.1")
    if host not in ({"postgres", "127.0.0.1"} if container else {"127.0.0.1"}):
        raise DatabaseConfigurationError("Niedozwolony host bazy lokalnej.")
    try:
        port = int(os.environ.get("AGENTAI_DB_PORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise DatabaseConfigurationError("Nieprawidlowy port bazy.") from None
    path = os.environ.get("AGENTAI_DB_PASSWORD_FILE", "")
    if not path:
        raise DatabaseConfigurationError("Brak konfiguracji pliku hasla bazy.")
    try:
        password = Path(path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        raise DatabaseConfigurationError("Nie mozna odczytac hasla bazy.") from None
    if not re.fullmatch(r"[a-fA-F0-9]{64}", password):
        raise DatabaseConfigurationError("Nieprawidlowy format hasla z Etapu 3.")
    return URL.create("postgresql+psycopg", username="agentai", password=password,
                      host=host, port=port, database="agentai")
