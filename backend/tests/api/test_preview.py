"""Live preview access rules (F9). The stream itself needs a webcam and is tested by hand."""

from fastapi.testclient import TestClient

from tests.conftest import auth


def test_preview_token_admin_only(client: TestClient, admin_token: str, client_token: str) -> None:
    """FR-34 / NFR-2: only the admin can start a live preview."""
    assert client.get("/api/v1/preview/token", headers=auth(client_token)).status_code == 403
    r = client.get("/api/v1/preview/token", headers=auth(admin_token))
    assert r.status_code == 200
    assert r.json()["expires_in"] == 60


def test_stream_rejects_bad_token(client: TestClient, admin_token: str) -> None:
    """FR-34: the stream needs a valid preview token, not a login token."""
    assert client.get("/api/v1/preview/stream", params={"token": "nope"}).status_code == 401
    assert client.get("/api/v1/preview/stream", params={"token": admin_token}).status_code == 401
