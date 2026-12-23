"""Tests for the dashboard API endpoints. Owned by Ali (F7)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import BusinessType, Client, Site, SiteStatus, Video, utcnow

TZ = ZoneInfo(settings.LOCAL_TIMEZONE)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _add_video(
    session: Session,
    site_id: int,
    recorded_start: datetime,
    duration_s: float,
    *,
    processed: bool = True,
) -> Video:
    video = Video(
        site_id=site_id,
        original_filename="test.mp4",
        recorded_start=recorded_start,
        duration_s=duration_s,
        fps=25.0,
        width=1920,
        height=1080,
        processed_at=utcnow() if processed else None,
    )
    session.add(video)
    session.commit()
    session.refresh(video)
    return video


def test_list_sites_filters_by_owner_and_status(
    client: TestClient,
    session: Session,
    client_a: Client,
    client_b: Client,
    seeded_site: Site,
    admin_token: str,
    client_token: str,
    other_client_token: str,
) -> None:
    """FR-24: client A lists only A's published sites; admin lists all sites."""
    assert client_a.id is not None
    assert client_b.id is not None

    unpublished = Site(
        client_id=client_a.id,
        name="Site A2",
        business_type=BusinessType.cafe,
        status=SiteStatus.unpublished,
    )
    draft = Site(
        client_id=client_a.id,
        name="Site A3",
        business_type=BusinessType.cafe,
        status=SiteStatus.draft,
    )
    other_published = Site(
        client_id=client_b.id,
        name="Site B1",
        business_type=BusinessType.pharmacy,
        status=SiteStatus.published,
        published_at=utcnow(),
    )
    session.add_all([unpublished, draft, other_published])
    session.commit()

    res_a = client.get("/api/v1/dashboard/sites", headers=_auth(client_token))
    assert res_a.status_code == 200
    assert [s["id"] for s in res_a.json()] == [seeded_site.id]

    res_b = client.get("/api/v1/dashboard/sites", headers=_auth(other_client_token))
    assert res_b.status_code == 200
    assert [s["id"] for s in res_b.json()] == [other_published.id]

    res_admin = client.get("/api/v1/dashboard/sites", headers=_auth(admin_token))
    assert res_admin.status_code == 200
    assert {s["id"] for s in res_admin.json()} == {
        seeded_site.id,
        unpublished.id,
        draft.id,
        other_published.id,
    }


def test_list_sites_requires_auth(client: TestClient) -> None:
    """FR-24: listing dashboard sites without a token returns 401."""
    res = client.get("/api/v1/dashboard/sites")
    assert res.status_code == 401


def test_list_sites_date_range_uses_processed_videos_in_local_tz(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-29: site date range counts only processed videos in local Amman days."""
    assert seeded_site.id is not None

    # No processed videos yet -> nulls and 0 days
    res_empty = client.get("/api/v1/dashboard/sites", headers=_auth(client_token))
    assert res_empty.status_code == 200
    empty_site = res_empty.json()[0]
    assert empty_site["data_from"] is None
    assert empty_site["data_to"] is None
    assert empty_site["days_of_data"] == 0

    # Ends at exact 00:00:00 Amman on Dec 27 -> half-open [start, end) counts only Dec 26
    _add_video(
        session,
        seeded_site.id,
        datetime(2026, 12, 26, 23, 0, tzinfo=TZ),
        duration_s=3600.0,
        processed=True,
    )
    # Processed video on Dec 28
    _add_video(
        session,
        seeded_site.id,
        datetime(2026, 12, 28, 8, 0, tzinfo=TZ),
        duration_s=7200.0,
        processed=True,
    )
    # Unprocessed video on Dec 29 must be ignored
    _add_video(
        session,
        seeded_site.id,
        datetime(2026, 12, 29, 8, 0, tzinfo=TZ),
        duration_s=3600.0,
        processed=False,
    )

    res = client.get("/api/v1/dashboard/sites", headers=_auth(client_token))
    assert res.status_code == 200
    site = res.json()[0]
    assert site["data_from"] == "2026-12-26"
    assert site["data_to"] == "2026-12-28"
    assert site["days_of_data"] == 2
