"""Skeleton smoke tests: the app starts, login works, roles are separated."""

from fastapi.testclient import TestClient

from app.api.deps import get_site_for_viewer
from app.models import Site
from tests.conftest import auth


def test_health(client: TestClient) -> None:
    assert client.get("/api/v1/health").json() == {"status": "ok"}


def test_me_requires_token(client: TestClient) -> None:
    """FR-1: no page but login without a valid token."""
    assert client.get("/api/v1/users/me").status_code == 401


def test_login_and_me(client: TestClient, admin_token: str) -> None:
    """FR-1: valid credentials give a token that identifies the user."""
    r = client.get("/api/v1/users/me", headers=auth(admin_token))
    assert r.status_code == 200
    assert r.json()["role"] == "admin"


def test_wrong_password(client: TestClient, admin_token: str) -> None:
    r = client.post(
        "/api/v1/login/access-token", data={"username": "admin@test.jo", "password": "nope"}
    )
    assert r.status_code == 400


def test_site_access_rule(
    session, seeded_site: Site, client_token: str, other_client_token: str
) -> None:
    """NFR-2: get_site_for_viewer lets the owner in and blocks other clients."""
    import pytest
    from fastapi import HTTPException
    from sqlmodel import select

    from app.models import User

    owner = session.exec(select(User).where(User.email == "a@test.jo")).one()
    other = session.exec(select(User).where(User.email == "b@test.jo")).one()
    assert get_site_for_viewer(seeded_site.id, session, owner).id == seeded_site.id
    with pytest.raises(HTTPException) as exc:
        get_site_for_viewer(seeded_site.id, session, other)
    assert exc.value.status_code == 403
