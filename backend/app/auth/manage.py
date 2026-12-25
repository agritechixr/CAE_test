"""Account admin from the command line.

    python -m app.auth.manage make-admin student@example.com
    python -m app.auth.manage make-tester student@example.com   (opens every test free; no admin pages)
    python -m app.auth.manage list
"""
import sys

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore
from app.auth.validation import parse_identifier
from app.core.config import get_settings


def main(argv: list[str]) -> int:
    settings = get_settings()
    store = CsvUserStore(settings.users_csv_path)
    if len(argv) == 2 and argv[0] in ("make-admin", "make-tester", "make-student"):
        kind, value = parse_identifier(argv[1])
        user = store.find(email=value) if kind == "email" else store.find(phone=value)
        if user is None:
            print(f"No account for {argv[1]}: sign up on the website first.")
            return 1
        role = argv[0].removeprefix("make-")
        store.update(user.id, role=role)
        CsvAuditLog(settings.audit_csv_path).record("cli", "admin.user.update", user.id, {"role": role})
        print(f"{user.name} <{user.email}> is now {role}.")
        return 0
    if argv == ["list"]:
        for u in store.all():
            print(f"{u.role:8} {'active' if u.is_active else 'disabled':8} {u.email:35} {u.phone}  {u.name}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
