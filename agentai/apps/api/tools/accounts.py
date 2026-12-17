"""Operator-only provisioning; passwords are entered interactively, never in argv."""
import argparse
import getpass
from uuid import UUID
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from app.auth.models import Account, LoginSession
from app.auth.passwords import hash_password, normalize_username
from app.db.engine import get_engine
from app.db.models import StudentProfile, User


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["teacher", "student", "reset-password", "disable"])
    parser.add_argument("username")
    parser.add_argument("--owner-id", type=UUID)
    parser.add_argument("--student-id", type=UUID)
    args = parser.parse_args()
    username = normalize_username(args.username)
    with Session(get_engine()) as session:
        account = session.scalar(select(Account).where(Account.username == username))
        if args.action == "disable":
            if account is None:
                raise ValueError("Konto nie istnieje.")
            account.active = False
            session.execute(delete(LoginSession).where(LoginSession.account_id == account.id))
        else:
            if args.action == "reset-password" and account is None:
                raise ValueError("Konto nie istnieje.")
            if args.action != "reset-password" and account is not None:
                raise ValueError("Login jest zajęty. Nie zmieniono konta.")
            password = getpass.getpass("Hasło startowe (15–128 znaków): ")
            if password != getpass.getpass("Powtórz hasło: "):
                raise ValueError("Hasła są różne.")
            encoded = hash_password(password)
            password = ""
            if account is None:
                if args.owner_id is None:
                    if args.action != "teacher":
                        raise ValueError("Uczeń wymaga właściciela i istniejącego profilu.")
                    owner = User(display_name="Nauczyciel")
                    session.add(owner)
                    session.flush()
                    owner_id = owner.id
                else:
                    owner_id = args.owner_id
                    owner = session.get(User, owner_id)
                    if owner is None or not owner.is_active:
                        raise ValueError("Nieaktywny lub nieznany właściciel.")
                if args.action == "student":
                    student = session.get(StudentProfile, args.student_id) if args.student_id else None
                    if student is None or student.owner_id != owner_id:
                        raise ValueError("Profil nie należy do nauczyciela.")
                elif args.student_id:
                    raise ValueError("Konto nauczyciela nie przyjmuje profilu ucznia.")
                account = Account(username=username, password_hash=encoded,
                    role="TEACHER" if args.action == "teacher" else "STUDENT",
                    owner_id=owner_id, student_id=args.student_id, active=True, must_change_password=True)
                session.add(account)
            else:
                account.password_hash = encoded
                account.must_change_password = True
                session.execute(delete(LoginSession).where(LoginSession.account_id == account.id))
        session.commit()
    print("Operacja konta zakończona. Nie wypisano hasła ani sesji.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No database exceptions, password hashes or connection details in output.
        print("Operacja nieudana. Sprawdź parametry i konfigurację. Nie publikuj diagnostyki bazy.")
        raise SystemExit(1) from None
