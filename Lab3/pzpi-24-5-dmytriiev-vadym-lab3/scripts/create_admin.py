"""Create or promote a Calure superuser from the command line.

Usage:
    python scripts/create_admin.py admin@example.com "StrongPass123" "Administrator"
"""


from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.database import SessionLocal
from app.models import User


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    email = sys.argv[1].strip().lower()
    password = sys.argv[2]
    display_name = sys.argv[3] if len(sys.argv) > 3 else "System administrator"
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                display_name=display_name,
                password_hash=hash_password(password),
                locale="uk",
                timezone="Europe/Kyiv",
                is_active=True,
                is_superuser=True,
            )
            db.add(user)
            print(f"Created superuser {email}")
        else:
            user.password_hash = hash_password(password)
            user.is_active = True
            user.is_superuser = True
            if display_name:
                user.display_name = display_name
            print(f"Updated superuser {email}")
        db.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
