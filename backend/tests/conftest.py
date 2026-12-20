"""Shared test fixtures. Owned by Zaid. Contract section 9.

Tests run against a separate database (default "traffic_test", override with
TEST_POSTGRES_DB), which is wiped before the test run and after every test. Create it once:
    docker compose exec db createdb -U traffic traffic_test
"""

import os

# Must happen before anything from `app` is imported (settings are read at import time).
os.environ["POSTGRES_DB"] = os.environ.get("TEST_POSTGRES_DB", "traffic_test")

from collections.abc import Generator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlmodel import Session, SQLModel  # noqa: E402

from app.core.db import engine  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BusinessType, Client, Role, Site, SiteStatus, User, utcnow  # noqa: E402

PASSWORD = "testpass123"


@pytest.fixture(scope="session", autouse=True)
def _create_schema() -> Generator[None, None, None]:
    assert engine.url.database.endswith("_test"), "Refusing to run tests on a non-test DB"
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _clean_tables() -> Generator[None, None, None]:
    yield
    tables = ", ".join(f'"{t.name}"' for t in SQLModel.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def session() -> Generator[Session, None, None]:
    with Session(engine) as s:
        yield s


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


def make_user(session: Session, email: str, role: Role, client_id: int | None = None) -> User:
    user = User(
        email=email,
        hashed_password=get_password_hash(PASSWORD),
        role=role,
        client_id=client_id,
        full_name=email.split("@")[0],
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def login(client: TestClient, email: str, password: str = PASSWORD) -> str:
    r = client.post("/api/v1/login/access-token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client_a(session: Session) -> Client:
    c = Client(name="Client A")
    session.add(c)
    session.commit()
    session.refresh(c)
    return c


@pytest.fixture
def client_b(session: Session) -> Client:
    c = Client(name="Client B")
    session.add(c)
    session.commit()
    session.refresh(c)
    return c


@pytest.fixture
def seeded_site(session: Session, client_a: Client) -> Site:
    """A published site belonging to client A."""
    site = Site(
        client_id=client_a.id,
        name="Site A1",
        business_type=BusinessType.cafe,
        status=SiteStatus.published,
        published_at=utcnow(),
    )
    session.add(site)
    session.commit()
    session.refresh(site)
    return site


@pytest.fixture
def admin_token(client: TestClient, session: Session) -> str:
    make_user(session, "admin@test.jo", Role.admin)
    return login(client, "admin@test.jo")


@pytest.fixture
def client_token(client: TestClient, session: Session, client_a: Client) -> str:
    """A user of client A (owns seeded_site)."""
    make_user(session, "a@test.jo", Role.client, client_a.id)
    return login(client, "a@test.jo")


@pytest.fixture
def other_client_token(client: TestClient, session: Session, client_b: Client) -> str:
    """A user of client B (must never see client A's data)."""
    make_user(session, "b@test.jo", Role.client, client_b.id)
    return login(client, "b@test.jo")
