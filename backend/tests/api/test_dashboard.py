"""Tests for the dashboard API endpoints. Owned by Ali (F7)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models import (
    BusinessType,
    Client,
    Direction,
    IntervalCount,
    ObjectClass,
    Site,
    SiteStatus,
    StopEvent,
    StopKind,
    Video,
    utcnow,
)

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


def _add_count(
    session: Session,
    video_id: int,
    site_id: int,
    interval_start: datetime,
    object_class: ObjectClass,
    direction: Direction,
    count: int,
    *,
    reachable: bool = True,
) -> None:
    session.add(
        IntervalCount(
            video_id=video_id,
            site_id=site_id,
            interval_start=interval_start,
            object_class=object_class,
            direction=direction,
            reachable=reachable,
            count=count,
        )
    )
    session.commit()


def _add_stop(
    session: Session,
    video_id: int,
    site_id: int,
    kind: StopKind,
    object_class: ObjectClass,
    start_ts: datetime,
    duration_s: float,
) -> None:
    session.add(
        StopEvent(
            video_id=video_id,
            site_id=site_id,
            kind=kind,
            object_class=object_class,
            start_ts=start_ts,
            end_ts=start_ts + timedelta(seconds=duration_s),
            duration_s=duration_s,
        )
    )
    session.commit()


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


def test_summary_and_timeseries_access_control(
    client: TestClient,
    session: Session,
    client_a: Client,
    seeded_site: Site,
    admin_token: str,
    client_token: str,
    other_client_token: str,
) -> None:
    """FR-24/FR-25: enforce 401/403/404 and admin review access on summary & timeseries."""
    assert client_a.id is not None
    assert seeded_site.id is not None

    draft_site = Site(
        client_id=client_a.id,
        name="Draft A",
        business_type=BusinessType.cafe,
        status=SiteStatus.draft,
    )
    session.add(draft_site)
    session.commit()
    session.refresh(draft_site)
    assert draft_site.id is not None

    for path in ("summary", "timeseries"):
        url = f"/api/v1/dashboard/sites/{seeded_site.id}/{path}"
        assert client.get(url).status_code == 401
        assert client.get(url, headers=_auth(other_client_token)).status_code == 403

        missing_url = f"/api/v1/dashboard/sites/9999/{path}"
        assert client.get(missing_url, headers=_auth(admin_token)).status_code == 404

        draft_url = f"/api/v1/dashboard/sites/{draft_site.id}/{path}"
        assert client.get(draft_url, headers=_auth(client_token)).status_code == 403
        assert client.get(draft_url, headers=_auth(admin_token)).status_code == 200


def test_summary_empty_site_returns_null_shares_and_peaks(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-29: site with no processed video returns null share/peaks and 0 days."""
    assert seeded_site.id is not None
    _add_video(
        session,
        seeded_site.id,
        datetime(2026, 12, 21, 8, 0, tzinfo=TZ),
        duration_s=3600.0,
        processed=False,
    )

    res = client.get(
        f"/api/v1/dashboard/sites/{seeded_site.id}/summary",
        headers=_auth(client_token),
    )
    assert res.status_code == 200
    assert res.json() == {
        "total_vehicles": 0,
        "total_pedestrians": 0,
        "reachable_share": None,
        "peak_hour": None,
        "busiest_weekday": None,
        "vehicle_stops": 0,
        "pedestrian_lingers": 0,
        "days_of_data": 0,
    }


def test_summary_counts_averages_stops_and_date_filter(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-25/FR-29: averages divide only by covered local days and ignore unprocessed videos."""
    assert seeded_site.id is not None
    sid = seeded_site.id

    # Mon Dec 21, 08:00-10:00 Amman (covers hours 8 and 9)
    v1 = _add_video(session, sid, datetime(2026, 12, 21, 8, 0, tzinfo=TZ), 7200.0)
    assert v1.id is not None
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 21, 8, 0, tzinfo=TZ),
        ObjectClass.car,
        Direction.a_to_b,
        10,
        reachable=True,
    )
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 21, 8, 15, tzinfo=TZ),
        ObjectClass.person,
        Direction.b_to_a,
        5,
        reachable=False,
    )
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 21, 9, 0, tzinfo=TZ),
        ObjectClass.bus,
        Direction.a_to_b,
        2,
        reachable=True,
    )
    _add_stop(
        session,
        v1.id,
        sid,
        StopKind.vehicle_stop,
        ObjectClass.car,
        datetime(2026, 12, 21, 8, 10, tzinfo=TZ),
        120.0,
    )
    _add_stop(
        session,
        v1.id,
        sid,
        StopKind.pedestrian_linger,
        ObjectClass.person,
        datetime(2026, 12, 21, 8, 20, tzinfo=TZ),
        30.0,
    )

    # Mon Dec 28, 08:00-09:00 Amman (second covered Monday for hour 8)
    v2 = _add_video(session, sid, datetime(2026, 12, 28, 8, 0, tzinfo=TZ), 3600.0)
    assert v2.id is not None
    _add_count(
        session,
        v2.id,
        sid,
        datetime(2026, 12, 28, 8, 0, tzinfo=TZ),
        ObjectClass.truck,
        Direction.a_to_b,
        3,
        reachable=True,
    )
    _add_count(
        session,
        v2.id,
        sid,
        datetime(2026, 12, 28, 8, 30, tzinfo=TZ),
        ObjectClass.person,
        Direction.a_to_b,
        2,
        reachable=False,
    )
    _add_stop(
        session,
        v2.id,
        sid,
        StopKind.vehicle_stop,
        ObjectClass.truck,
        datetime(2026, 12, 28, 8, 15, tzinfo=TZ),
        180.0,
    )

    # Tue Dec 22, 14:00-15:00 Amman (highest average hour and weekday)
    v3 = _add_video(session, sid, datetime(2026, 12, 22, 14, 0, tzinfo=TZ), 3600.0)
    assert v3.id is not None
    _add_count(
        session,
        v3.id,
        sid,
        datetime(2026, 12, 22, 14, 0, tzinfo=TZ),
        ObjectClass.bicycle,
        Direction.a_to_b,
        4,
        reachable=True,
    )
    _add_count(
        session,
        v3.id,
        sid,
        datetime(2026, 12, 22, 14, 15, tzinfo=TZ),
        ObjectClass.motorcycle,
        Direction.b_to_a,
        4,
        reachable=False,
    )
    _add_count(
        session,
        v3.id,
        sid,
        datetime(2026, 12, 22, 14, 30, tzinfo=TZ),
        ObjectClass.person,
        Direction.a_to_b,
        10,
        reachable=True,
    )

    # Unprocessed video on Wed Dec 23 must be ignored completely
    v4 = _add_video(session, sid, datetime(2026, 12, 23, 12, 0, tzinfo=TZ), 3600.0, processed=False)
    assert v4.id is not None
    _add_count(
        session,
        v4.id,
        sid,
        datetime(2026, 12, 23, 12, 0, tzinfo=TZ),
        ObjectClass.car,
        Direction.a_to_b,
        999,
        reachable=True,
    )
    _add_stop(
        session,
        v4.id,
        sid,
        StopKind.vehicle_stop,
        ObjectClass.car,
        datetime(2026, 12, 23, 12, 10, tzinfo=TZ),
        120.0,
    )

    res_all = client.get(f"/api/v1/dashboard/sites/{sid}/summary", headers=_auth(client_token))
    assert res_all.status_code == 200
    assert res_all.json() == {
        "total_vehicles": 23,
        "total_pedestrians": 17,
        "reachable_share": 0.725,
        "peak_hour": {"weekday": 1, "hour": 14, "avg_count": 18.0},
        "busiest_weekday": {"weekday": 1, "avg_count": 18.0},
        "vehicle_stops": 2,
        "pedestrian_lingers": 1,
        "days_of_data": 3,
    }

    # Filtered to Mon Dec 21 only
    res_day = client.get(
        f"/api/v1/dashboard/sites/{sid}/summary",
        params={"from": "2026-12-21", "to": "2026-12-21"},
        headers=_auth(client_token),
    )
    assert res_day.status_code == 200
    assert res_day.json() == {
        "total_vehicles": 12,
        "total_pedestrians": 5,
        "reachable_share": 0.7059,
        "peak_hour": {"weekday": 0, "hour": 8, "avg_count": 15.0},
        "busiest_weekday": {"weekday": 0, "avg_count": 17.0},
        "vehicle_stops": 1,
        "pedestrian_lingers": 1,
        "days_of_data": 1,
    }

    # Uncovered date range returns empty summary
    res_gap = client.get(
        f"/api/v1/dashboard/sites/{sid}/summary",
        params={"from": "2026-12-24", "to": "2026-12-25"},
        headers=_auth(client_token),
    )
    assert res_gap.status_code == 200
    assert res_gap.json()["days_of_data"] == 0
    assert res_gap.json()["reachable_share"] is None
    assert res_gap.json()["peak_hour"] is None
    assert res_gap.json()["busiest_weekday"] is None


def test_summary_reachable_share_is_one_when_all_reachable(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-25: reachable_share is 1.0 when all crossings are reachable (e.g. both)."""
    assert seeded_site.id is not None
    sid = seeded_site.id
    v = _add_video(session, sid, datetime(2026, 12, 26, 10, 0, tzinfo=TZ), 3600.0)
    assert v.id is not None
    _add_count(
        session,
        v.id,
        sid,
        datetime(2026, 12, 26, 10, 0, tzinfo=TZ),
        ObjectClass.car,
        Direction.a_to_b,
        6,
        reachable=True,
    )
    _add_count(
        session,
        v.id,
        sid,
        datetime(2026, 12, 26, 10, 15, tzinfo=TZ),
        ObjectClass.person,
        Direction.b_to_a,
        4,
        reachable=True,
    )

    res = client.get(f"/api/v1/dashboard/sites/{sid}/summary", headers=_auth(client_token))
    assert res.status_code == 200
    assert res.json()["reachable_share"] == 1.0
    assert res.json()["total_vehicles"] == 6
    assert res.json()["total_pedestrians"] == 4


def test_timeseries_buckets_gaps_and_class_filter(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-25/FR-29: bucketed counts, null on uncovered intervals, 0 on quiet covered ones."""
    assert seeded_site.id is not None
    sid = seeded_site.id

    v1 = _add_video(session, sid, datetime(2026, 12, 26, 8, 0, tzinfo=TZ), 3600.0)
    assert v1.id is not None
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 26, 8, 0, tzinfo=TZ),
        ObjectClass.car,
        Direction.a_to_b,
        10,
    )
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 26, 8, 15, tzinfo=TZ),
        ObjectClass.car,
        Direction.b_to_a,
        5,
    )
    _add_count(
        session,
        v1.id,
        sid,
        datetime(2026, 12, 26, 8, 30, tzinfo=TZ),
        ObjectClass.person,
        Direction.a_to_b,
        7,
    )

    v2 = _add_video(session, sid, datetime(2026, 12, 27, 10, 0, tzinfo=TZ), 3600.0)
    assert v2.id is not None
    _add_count(
        session,
        v2.id,
        sid,
        datetime(2026, 12, 27, 10, 0, tzinfo=TZ),
        ObjectClass.bus,
        Direction.a_to_b,
        3,
    )

    url = f"/api/v1/dashboard/sites/{sid}/timeseries"

    # Hour bucket on Dec 26 (24 Amman hours starting at 00:00 +03:00 = 2026-12-25T21:00Z)
    res_hour = client.get(
        url,
        params={"from": "2026-12-26", "to": "2026-12-26", "bucket": "hour"},
        headers=_auth(client_token),
    )
    assert res_hour.status_code == 200
    hour_pts = res_hour.json()["points"]
    assert len(hour_pts) == 24
    assert datetime.fromisoformat(hour_pts[0]["start"]) == datetime(2026, 12, 26, 0, 0, tzinfo=TZ)
    assert hour_pts[0]["has_data"] is False
    assert hour_pts[0]["counts"] is None
    assert hour_pts[8]["has_data"] is True
    assert hour_pts[8]["counts"] == {
        "person": 7,
        "bicycle": 0,
        "car": 15,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0,
    }
    assert hour_pts[9]["has_data"] is False
    assert hour_pts[9]["counts"] is None

    # 15min bucket on Dec 26 (08:45 is covered with 0 crossings; 09:00 is uncovered)
    res_15 = client.get(
        url,
        params={"from": "2026-12-26", "to": "2026-12-26", "bucket": "15min"},
        headers=_auth(client_token),
    )
    assert res_15.status_code == 200
    pts_15 = res_15.json()["points"]
    assert len(pts_15) == 96
    assert pts_15[32]["counts"]["car"] == 10
    assert pts_15[33]["counts"]["car"] == 5
    assert pts_15[34]["counts"]["person"] == 7
    assert pts_15[35]["has_data"] is True
    assert pts_15[35]["counts"] == {
        "person": 0,
        "bicycle": 0,
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0,
    }
    assert pts_15[36]["has_data"] is False
    assert pts_15[36]["counts"] is None

    # Day bucket across Dec 26-28 (Dec 28 uncovered)
    res_day = client.get(
        url,
        params={"from": "2026-12-26", "to": "2026-12-28", "bucket": "day"},
        headers=_auth(client_token),
    )
    assert res_day.status_code == 200
    day_pts = res_day.json()["points"]
    assert len(day_pts) == 3
    assert day_pts[0]["has_data"] is True
    assert day_pts[0]["counts"]["car"] == 15
    assert day_pts[0]["counts"]["person"] == 7
    assert day_pts[1]["has_data"] is True
    assert day_pts[1]["counts"]["bus"] == 3
    assert day_pts[2]["has_data"] is False
    assert day_pts[2]["counts"] is None

    # Class filter drops person from Dec 26 totals
    res_filtered = client.get(
        url,
        params={
            "from": "2026-12-26",
            "to": "2026-12-27",
            "bucket": "day",
            "classes": "car,bus",
        },
        headers=_auth(client_token),
    )
    assert res_filtered.status_code == 200
    f_pts = res_filtered.json()["points"]
    assert f_pts[0]["counts"]["car"] == 15
    assert f_pts[0]["counts"]["person"] == 0
    assert f_pts[1]["counts"]["bus"] == 3
    assert f_pts[1]["counts"]["car"] == 0

    # Validation errors
    assert (
        client.get(url, params={"classes": "plane"}, headers=_auth(client_token)).status_code == 422
    )
    assert (
        client.get(url, params={"bucket": "week"}, headers=_auth(client_token)).status_code == 422
    )


def test_summary_and_timeseries_reject_invalid_or_huge_date_ranges(
    client: TestClient,
    session: Session,
    seeded_site: Site,
    client_token: str,
) -> None:
    """FR-25: reject out-of-bounds, reversed, and oversized date ranges with 400."""
    assert seeded_site.id is not None
    sid = seeded_site.id
    _add_video(session, sid, datetime(2026, 12, 26, 8, 0, tzinfo=TZ), 3600.0)

    bad_params = [
        {"from": "0001-01-01", "to": "9999-12-31"},
        {"from": "0002-01-01"},
        {"to": "9999-12-31"},
        {"from": "2024-01-01", "to": "2025-01-01"},  # 367 days
        {"from": "2026-12-27", "to": "2026-12-20"},  # reversed
        {"from": "2020-01-01"},  # open-ended span > 366 days to 2026-12-26
    ]
    for path in ("summary", "timeseries"):
        url = f"/api/v1/dashboard/sites/{sid}/{path}"
        for params in bad_params:
            res = client.get(url, params=params, headers=_auth(client_token))
            assert res.status_code == 400, f"{path} {params} -> {res.status_code}: {res.text}"

    # Exactly 366 days (leap year) is allowed
    ok_summary = client.get(
        f"/api/v1/dashboard/sites/{sid}/summary",
        params={"from": "2024-01-01", "to": "2024-12-31"},
        headers=_auth(client_token),
    )
    assert ok_summary.status_code == 200
    ok_ts = client.get(
        f"/api/v1/dashboard/sites/{sid}/timeseries",
        params={"from": "2024-01-01", "to": "2024-12-31", "bucket": "day"},
        headers=_auth(client_token),
    )
    assert ok_ts.status_code == 200
    assert len(ok_ts.json()["points"]) == 366
