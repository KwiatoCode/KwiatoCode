"""Creates only one technical local owner; never inserts students."""
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import User
from app.local_access import internal_token, local_owner_id


def initialize_owner(engine: Engine) -> None:
    owner = local_owner_id()
    internal_token()  # A broken access configuration must prevent startup.
    with Session(engine) as session:
        row = session.get(User, owner)
        if row is None:
            session.add(User(id=owner, display_name="Korepetytor lokalny"))
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
            row = session.get(User, owner)
        if row is None or not row.is_active:
            raise RuntimeError("Lokalne konto korepetytora nie jest aktywne.")
    print("WLASCICIEL OK: lokalny tryb jednego korepetytora; to nie jest logowanie.", flush=True)
