"""Dashboard queries over interval_count, stop_event and video coverage. Owned by Ali.

Rules (docs/CONTRACT.md 4.2 and 5.5):
- Group by weekday/hour in settings.LOCAL_TIMEZONE (Asia/Amman).
- An interval has data only if a processed video covers it; otherwise return None,
  never 0 (FR-29).
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlmodel import Session, col, select

from app.core.config import settings
from app.models import Client, Role, Site, SiteStatus, User, Video
from app.schemas.dashboard import DashboardSite

LOCAL_TZ = ZoneInfo(settings.LOCAL_TIMEZONE)


def _video_local_dates(recorded_start: datetime, duration_s: float) -> set[date]:
    """Return every local calendar date overlapped by [recorded_start, end)."""
    if duration_s <= 0:
        return set()
    start_local = recorded_start.astimezone(LOCAL_TZ)
    end_local = (recorded_start + timedelta(seconds=duration_s)).astimezone(LOCAL_TZ)
    # Half-open interval [start, end): subtract 1 microsecond so a video ending
    # at exactly 00:00:00 does not count the next day as having data.
    last_included = end_local - timedelta(microseconds=1)

    dates: set[date] = set()
    current = start_local.date()
    last_date = last_included.date()
    while current <= last_date:
        dates.add(current)
        current += timedelta(days=1)
    return dates


def list_dashboard_sites(session: Session, user: User) -> list[DashboardSite]:
    """Return visible dashboard sites: all for admin, own published for client (FR-24)."""
    stmt = select(Site, Client.name).join(Client, col(Site.client_id) == col(Client.id))
    if user.role != Role.admin:
        if user.client_id is None:
            return []
        stmt = stmt.where(
            col(Site.client_id) == user.client_id,
            col(Site.status) == SiteStatus.published,
        )
    stmt = stmt.order_by(col(Client.name), col(Site.name), col(Site.id))
    rows = session.exec(stmt).all()

    site_ids = [site.id for site, _ in rows if site.id is not None]
    dates_by_site: dict[int, set[date]] = {site_id: set() for site_id in site_ids}

    if site_ids:
        videos = session.exec(
            select(Video).where(
                col(Video.site_id).in_(site_ids),
                col(Video.processed_at).is_not(None),
            )
        ).all()
        for video in videos:
            dates_by_site[video.site_id].update(
                _video_local_dates(video.recorded_start, video.duration_s)
            )

    result: list[DashboardSite] = []
    for site, client_name in rows:
        if site.id is None:
            continue
        site_dates = dates_by_site[site.id]
        result.append(
            DashboardSite(
                id=site.id,
                name=site.name,
                client_name=client_name,
                business_type=site.business_type,
                status=site.status,
                data_from=min(site_dates) if site_dates else None,
                data_to=max(site_dates) if site_dates else None,
                days_of_data=len(site_dates),
            )
        )
    return result
