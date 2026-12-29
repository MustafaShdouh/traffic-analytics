"""Dashboard queries over interval_count, stop_event and video coverage. Owned by Ali.

Rules (docs/CONTRACT.md 4.2 and 5.5):
- Group by weekday/hour in settings.LOCAL_TIMEZONE (Asia/Amman).
- An interval has data only if a processed video covers it; otherwise return None,
  never 0 (FR-29).
"""

from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlmodel import Session, col, select

from app.core.config import settings
from app.models import (
    VEHICLE_CLASSES,
    Client,
    IntervalCount,
    ObjectClass,
    Role,
    Site,
    SiteStatus,
    StopEvent,
    StopKind,
    User,
    Video,
)
from app.schemas.dashboard import (
    Bucket,
    BusiestWeekday,
    ClassCounts,
    DashboardSite,
    PeakHour,
    Summary,
    TimeSeries,
    TimeSeriesPoint,
)

LOCAL_TZ = ZoneInfo(settings.LOCAL_TIMEZONE)
ALL_CLASSES: frozenset[ObjectClass] = frozenset(ObjectClass)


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


def _local_day_start_utc(d: date) -> datetime:
    """Return 00:00:00 local time on date `d`, converted to UTC."""
    return datetime.combine(d, time.min, tzinfo=LOCAL_TZ).astimezone(UTC)


def _merge_intervals(intervals: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    """Sort and merge overlapping or touching [start, end) UTC intervals."""
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda pair: pair[0])
    merged: list[tuple[datetime, datetime]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _resolve_site_window(
    session: Session,
    site_id: int,
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date, list[int], list[tuple[datetime, datetime]]] | None:
    """Load processed videos for a site and clip them to [date_from, date_to]."""
    videos = session.exec(
        select(Video).where(
            col(Video.site_id) == site_id,
            col(Video.processed_at).is_not(None),
        )
    ).all()

    video_ids: list[int] = []
    raw_intervals: list[tuple[datetime, datetime]] = []
    all_dates: set[date] = set()
    for video in videos:
        if video.id is None or video.duration_s <= 0:
            continue
        video_ids.append(video.id)
        start_utc = video.recorded_start.astimezone(UTC)
        end_utc = start_utc + timedelta(seconds=video.duration_s)
        raw_intervals.append((start_utc, end_utc))
        all_dates.update(_video_local_dates(start_utc, video.duration_s))

    if not video_ids or not all_dates:
        return None

    start_date = date_from if date_from is not None else min(all_dates)
    end_date = date_to if date_to is not None else max(all_dates)
    if start_date > end_date:
        return None

    range_start_utc = _local_day_start_utc(start_date)
    range_end_utc = _local_day_start_utc(end_date + timedelta(days=1))

    clipped: list[tuple[datetime, datetime]] = []
    for start_utc, end_utc in raw_intervals:
        clip_start = max(start_utc, range_start_utc)
        clip_end = min(end_utc, range_end_utc)
        if clip_start < clip_end:
            clipped.append((clip_start, clip_end))

    return start_date, end_date, video_ids, _merge_intervals(clipped)


def _bucket_start_local(dt: datetime, bucket: Bucket) -> datetime:
    """Floor a timestamp to its bucket boundary in local Amman time."""
    local = dt.astimezone(LOCAL_TZ)
    if bucket == "15min":
        return local.replace(minute=(local.minute // 15) * 15, second=0, microsecond=0)
    if bucket == "hour":
        return local.replace(minute=0, second=0, microsecond=0)
    return datetime.combine(local.date(), time.min, tzinfo=LOCAL_TZ)


def _next_bucket_local(current: datetime, bucket: Bucket) -> datetime:
    """Return the start of the next bucket in local Amman time."""
    if bucket == "15min":
        return current + timedelta(minutes=15)
    if bucket == "hour":
        return current + timedelta(hours=1)
    return datetime.combine(current.date() + timedelta(days=1), time.min, tzinfo=LOCAL_TZ)


def _empty_summary() -> Summary:
    return Summary(
        total_vehicles=0,
        total_pedestrians=0,
        reachable_share=None,
        peak_hour=None,
        busiest_weekday=None,
        vehicle_stops=0,
        pedestrian_lingers=0,
        days_of_data=0,
    )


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


class DateRangeError(ValueError):
    """Raised when a requested dashboard date range is out of bounds or too wide."""


MIN_QUERY_DATE = date(2000, 1, 1)
MAX_QUERY_DATE = date(2100, 12, 31)
MAX_RANGE_DAYS = 366


def _validate_date_range(date_from: date | None, date_to: date | None) -> None:
    for label, d in (("from", date_from), ("to", date_to)):
        if d is not None and not (MIN_QUERY_DATE <= d <= MAX_QUERY_DATE):
            raise DateRangeError(
                f"The '{label}' date must be between {MIN_QUERY_DATE} and {MAX_QUERY_DATE}."
            )
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise DateRangeError("The 'from' date must be on or before the 'to' date.")
        if (date_to - date_from).days + 1 > MAX_RANGE_DAYS:
            raise DateRangeError(f"Date range cannot exceed {MAX_RANGE_DAYS} days.")


def get_site_summary(
    session: Session,
    site_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
) -> Summary:
    """Return KPI summary counts, reachable share, peak hour, and busiest weekday."""
    _validate_date_range(date_from, date_to)
    window = _resolve_site_window(session, site_id, date_from, date_to)
    if window is None:
        return _empty_summary()

    start_date, end_date, video_ids, merged_intervals = window
    if (end_date - start_date).days + 1 > MAX_RANGE_DAYS:
        raise DateRangeError(f"Date range cannot exceed {MAX_RANGE_DAYS} days.")
    if not merged_intervals:
        return _empty_summary()

    range_start_utc = _local_day_start_utc(start_date)
    range_end_utc = _local_day_start_utc(end_date + timedelta(days=1))

    # Track covered days per (weekday, hour) and per weekday so averages only
    # divide by days that actually have processed video (never uncovered days).
    covered_dates: set[date] = set()
    covered_hour_days: dict[tuple[int, int], set[date]] = defaultdict(set)
    covered_weekday_days: dict[int, set[date]] = defaultdict(set)

    for clip_start, clip_end in merged_intervals:
        duration_s = (clip_end - clip_start).total_seconds()
        covered_dates.update(_video_local_dates(clip_start, duration_s))
        cur = clip_start.astimezone(LOCAL_TZ).replace(minute=0, second=0, microsecond=0)
        last_hour = (
            (clip_end - timedelta(microseconds=1))
            .astimezone(LOCAL_TZ)
            .replace(minute=0, second=0, microsecond=0)
        )
        while cur <= last_hour:
            d = cur.date()
            covered_hour_days[(d.weekday(), cur.hour)].add(d)
            covered_weekday_days[d.weekday()].add(d)
            cur += timedelta(hours=1)

    count_rows = session.exec(
        select(
            IntervalCount.interval_start,
            IntervalCount.object_class,
            IntervalCount.reachable,
            IntervalCount.count,
        ).where(
            col(IntervalCount.site_id) == site_id,
            col(IntervalCount.video_id).in_(video_ids),
            col(IntervalCount.interval_start) >= range_start_utc,
            col(IntervalCount.interval_start) < range_end_utc,
        )
    ).all()

    total_vehicles = 0
    total_pedestrians = 0
    reachable_total = 0
    hour_totals: dict[tuple[int, int], int] = defaultdict(int)
    weekday_totals: dict[int, int] = defaultdict(int)

    for interval_start, obj_class, reachable, count in count_rows:
        if obj_class in VEHICLE_CLASSES:
            total_vehicles += count
        elif obj_class == ObjectClass.person:
            total_pedestrians += count
        if reachable:
            reachable_total += count

        local_dt = interval_start.astimezone(LOCAL_TZ)
        wd = local_dt.weekday()
        hour_totals[(wd, local_dt.hour)] += count
        weekday_totals[wd] += count

    total_crossings = total_vehicles + total_pedestrians
    reachable_share = round(reachable_total / total_crossings, 4) if total_crossings > 0 else None

    peak_hour: PeakHour | None = None
    if total_crossings > 0 and covered_hour_days:
        best_slot, best_avg = max(
            (
                (slot, hour_totals[slot] / len(days))
                for slot, days in covered_hour_days.items()
                if days
            ),
            key=lambda item: (item[1], -item[0][0], -item[0][1]),
        )
        peak_hour = PeakHour(
            weekday=best_slot[0],
            hour=best_slot[1],
            avg_count=round(best_avg, 2),
        )

    busiest_weekday: BusiestWeekday | None = None
    if total_crossings > 0 and covered_weekday_days:
        best_wd, best_avg = max(
            (
                (wd, weekday_totals[wd] / len(days))
                for wd, days in covered_weekday_days.items()
                if days
            ),
            key=lambda item: (item[1], -item[0]),
        )
        busiest_weekday = BusiestWeekday(
            weekday=best_wd,
            avg_count=round(best_avg, 2),
        )

    stop_kinds = session.exec(
        select(StopEvent.kind).where(
            col(StopEvent.site_id) == site_id,
            col(StopEvent.video_id).in_(video_ids),
            col(StopEvent.start_ts) >= range_start_utc,
            col(StopEvent.start_ts) < range_end_utc,
        )
    ).all()
    vehicle_stops = sum(1 for k in stop_kinds if k == StopKind.vehicle_stop)
    pedestrian_lingers = sum(1 for k in stop_kinds if k == StopKind.pedestrian_linger)

    return Summary(
        total_vehicles=total_vehicles,
        total_pedestrians=total_pedestrians,
        reachable_share=reachable_share,
        peak_hour=peak_hour,
        busiest_weekday=busiest_weekday,
        vehicle_stops=vehicle_stops,
        pedestrian_lingers=pedestrian_lingers,
        days_of_data=len(covered_dates),
    )


def get_site_timeseries(
    session: Session,
    site_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    bucket: Bucket = "hour",
    classes: frozenset[ObjectClass] | None = None,
) -> TimeSeries:
    """Return bucketed class counts; buckets with no processed video return counts=None (FR-29)."""
    _validate_date_range(date_from, date_to)
    window = _resolve_site_window(session, site_id, date_from, date_to)
    if window is None:
        return TimeSeries(bucket=bucket, points=[])

    start_date, end_date, video_ids, merged_intervals = window
    if (end_date - start_date).days + 1 > MAX_RANGE_DAYS:
        raise DateRangeError(f"Date range cannot exceed {MAX_RANGE_DAYS} days.")

    start_date, end_date, video_ids, merged_intervals = window
    range_start_utc = _local_day_start_utc(start_date)
    range_end_utc = _local_day_start_utc(end_date + timedelta(days=1))
    selected = classes if classes else ALL_CLASSES

    count_rows = session.exec(
        select(
            IntervalCount.interval_start,
            IntervalCount.object_class,
            IntervalCount.count,
        ).where(
            col(IntervalCount.site_id) == site_id,
            col(IntervalCount.video_id).in_(video_ids),
            col(IntervalCount.interval_start) >= range_start_utc,
            col(IntervalCount.interval_start) < range_end_utc,
            col(IntervalCount.object_class).in_(selected),
        )
    ).all()

    totals_by_bucket: dict[datetime, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for interval_start, obj_class, count in count_rows:
        b_start = _bucket_start_local(interval_start, bucket)
        totals_by_bucket[b_start][obj_class.value] += count

    points: list[TimeSeriesPoint] = []
    cur = datetime.combine(start_date, time.min, tzinfo=LOCAL_TZ)
    end_boundary = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=LOCAL_TZ)
    iv_idx = 0

    while cur < end_boundary:
        nxt = _next_bucket_local(cur, bucket)
        cur_utc = cur.astimezone(UTC)
        nxt_utc = nxt.astimezone(UTC)

        # Advance past merged video intervals that ended before this bucket began.
        while iv_idx < len(merged_intervals) and merged_intervals[iv_idx][1] <= cur_utc:
            iv_idx += 1

        has_data = iv_idx < len(merged_intervals) and merged_intervals[iv_idx][0] < nxt_utc
        points.append(
            TimeSeriesPoint(
                start=cur_utc,
                has_data=has_data,
                counts=ClassCounts(**totals_by_bucket[cur]) if has_data else None,
            )
        )
        cur = nxt

    return TimeSeries(bucket=bucket, points=points)
