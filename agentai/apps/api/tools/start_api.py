"""Only trusted, versioned migrations run before the API starts."""
import os
import sys

from app.auth.config import internet_mode, public_origin
from app.local_access import internal_token
from app.db.engine import get_engine
from app.db.readiness import check_database
from tools.local_owner import initialize_owner
from tools.migrate import upgrade_database


def main() -> None:
    try:
        if os.environ.get("AGENTAI_APPLY_MIGRATIONS") == "1":
            upgrade_database()
        else:
            check_database(get_engine())
        if internet_mode():
            public_origin()
            internal_token()
        else:
            initialize_owner(get_engine())
    except Exception as error:
        # Fail closed without putting passwords or query values in container logs.
        print(f"BLAD STARTU ({type(error).__name__}). Sprawdz konfiguracje bazy i plik hasla. "
              "Migracje wymagaja jawnego AGENTAI_APPLY_MIGRATIONS=1 i sprawdzonej kopii. Nie resetuj wolumenu. API nie zostalo uruchomione.", flush=True)
        raise SystemExit(1) from None
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app",
                             "--host", "0.0.0.0", "--port", "8000", "--no-access-log"])


if __name__ == "__main__":
    main()
