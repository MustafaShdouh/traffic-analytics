"""Create the first admin account (there is no public sign-up, FR-2).

uv run python -m app.scripts.create_admin
uv run python -m app.scripts.create_admin --email me@x.com --password secret123
"""

import argparse

from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import engine
from app.core.security import get_password_hash
from app.models import Role, User


def ensure_admin(session: Session, email: str, password: str) -> User:
    email = email.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if user is None:
        user = User(
            email=email,
            hashed_password=get_password_hash(password),
            full_name="Admin",
            role=Role.admin,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", default=settings.FIRST_ADMIN_EMAIL)
    parser.add_argument("--password", default=settings.FIRST_ADMIN_PASSWORD)
    args = parser.parse_args()
    with Session(engine) as session:
        user = ensure_admin(session, args.email, args.password)
    print(f"Admin ready: {user.email}")


if __name__ == "__main__":
    main()
