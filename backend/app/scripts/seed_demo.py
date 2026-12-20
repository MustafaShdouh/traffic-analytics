"""Fill the database with demo clients, sites and realistic fake traffic data.

    uv run python -m app.scripts.seed_demo

Safe to run again: it deletes the previous demo data first. Lets Ali and Adam build
their pages before the CV worker exists, and gives the defense demo a stable start.

Creates:
- admin (from .env FIRST_ADMIN_EMAIL / FIRST_ADMIN_PASSWORD)
- "Ahmad's Cafe"  -> user ahmad@demo.jo / demo12345, sites "University St." (published)
                     and "Rahibat St." (draft)
- "Noor Pharmacy" -> user noor@demo.jo / demo12345, site "Main St." (published)
- for each site: the last 4 days, 07:00-23:00 Amman time, one processed "video" per day
  with 15-minute interval counts and stop events. 23:00-07:00 is left as "No data".
"""

import math
import random
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlmodel import Session, delete, select

from app.core.config import settings
from app.core.db import engine
from app.core.security import get_password_hash
from app.models import (
    BusinessType,
    Client,
    Crossing,
    Direction,
    IntervalCount,
    Job,
    JobStatus,
    ObjectClass,
    Role,
    Site,
    SiteStatus,
    StopEvent,
    StopKind,
    User,
    Video,
    utcnow,
)
from app.scripts.create_admin import ensure_admin

DEMO_PASSWORD = "demo12345"
DAYS = 4
START_HOUR, END_HOUR = 7, 23
TZ = ZoneInfo(settings.LOCAL_TIMEZONE)

DEMO_CALIBRATION = {
    "line": {"p1": [0.05, 0.60], "p2": [0.95, 0.55]},
    "reachable_direction": "a_to_b",
    "stop_zone": [[0.55, 0.70], [0.95, 0.70], [0.95, 0.98], [0.55, 0.98]],
}

# Average count per 15 minutes at the busiest time of day, per class
PEAK_PER_15MIN = {
    ObjectClass.car: 70,
    ObjectClass.person: 30,
    ObjectClass.motorcycle: 5,
    ObjectClass.truck: 4,
    ObjectClass.bus: 3,
    ObjectClass.bicycle: 1,
}

DEMO = [
    (
        "Ahmad's Cafe",
        "ahmad@demo.jo",
        "Ahmad",
        [
            ("University St.", BusinessType.cafe, SiteStatus.published, 1.0),
            ("Rahibat St.", BusinessType.cafe, SiteStatus.draft, 0.6),
        ],
    ),
    (
        "Noor Pharmacy",
        "noor@demo.jo",
        "Noor",
        [("Main St.", BusinessType.pharmacy, SiteStatus.published, 1.3)],
    ),
]


def daily_curve(hour_float: float) -> float:
    """0..1 activity level: morning peak ~8:30, lunch ~13:30, evening peak ~18:00."""

    def bump(center: float, width: float, height: float) -> float:
        return height * math.exp(-((hour_float - center) ** 2) / (2 * width**2))

    return min(1.0, 0.15 + bump(8.5, 1.0, 0.75) + bump(13.5, 1.5, 0.5) + bump(18.0, 1.6, 0.85))


def day_factor(d: date) -> float:
    # Jordan's weekend is Friday (4) and Saturday (5)
    return {4: 0.7, 5: 0.85}.get(d.weekday(), 1.0)


def wipe_demo(session: Session) -> None:
    names = [c[0] for c in DEMO]
    clients = session.exec(select(Client).where(Client.name.in_(names))).all()  # type: ignore[attr-defined]
    for client in clients:
        sites = session.exec(select(Site).where(Site.client_id == client.id)).all()
        for site in sites:
            for model in (IntervalCount, StopEvent, Crossing):
                session.exec(delete(model).where(model.site_id == site.id))  # type: ignore[arg-type]
            videos = session.exec(select(Video).where(Video.site_id == site.id)).all()
            for video in videos:
                session.exec(delete(Job).where(Job.video_id == video.id))  # type: ignore[arg-type]
                session.delete(video)
            session.flush()
            session.delete(site)
        session.exec(delete(User).where(User.client_id == client.id))  # type: ignore[arg-type]
        session.flush()
        session.delete(client)
    session.commit()


def seed_site(session: Session, site: Site, scale: float, rng: random.Random) -> None:
    today = datetime.now(TZ).date()
    for day_offset in range(DAYS, 0, -1):
        d = today - timedelta(days=day_offset)
        start_local = datetime.combine(d, time(START_HOUR), tzinfo=TZ)
        duration_s = (END_HOUR - START_HOUR) * 3600.0
        video = Video(
            site_id=site.id,
            original_filename=f"demo_{site.name}_{d.isoformat()}.mp4",
            file_path=None,
            recorded_start=start_local,
            duration_s=duration_s,
            fps=25.0,
            width=1920,
            height=1080,
            calibration=DEMO_CALIBRATION,
            processed_at=utcnow(),
            deleted_at=utcnow(),
        )
        session.add(video)
        session.flush()
        session.add(
            Job(
                video_id=video.id,
                status=JobStatus.done,
                progress=100,
                processed_fps=48.0,
                started_at=utcnow(),
                finished_at=utcnow(),
            )
        )

        level_day = day_factor(d) * scale
        n_intervals = int(duration_s // 900)
        for i in range(n_intervals):
            start = start_local + timedelta(minutes=15 * i)
            level = daily_curve(start.hour + start.minute / 60) * level_day
            for cls, peak in PEAK_PER_15MIN.items():
                for direction, share in ((Direction.a_to_b, 0.55), (Direction.b_to_a, 0.45)):
                    mean = peak * level * share
                    count = max(0, int(rng.gauss(mean, max(1.0, mean * 0.15))))
                    if count:
                        session.add(
                            IntervalCount(
                                video_id=video.id,
                                site_id=site.id,
                                interval_start=start,
                                object_class=cls,
                                direction=direction,
                                reachable=direction == Direction.a_to_b,
                                count=count,
                            )
                        )
            # stops near the site
            for _ in range(rng.choices([0, 1, 2], weights=[3, 2, 1 + 3 * level])[0]):
                begin = start + timedelta(seconds=rng.randint(0, 800))
                dur = rng.uniform(60, 900)
                session.add(
                    StopEvent(
                        video_id=video.id,
                        site_id=site.id,
                        kind=StopKind.vehicle_stop,
                        object_class=ObjectClass.car,
                        start_ts=begin,
                        end_ts=begin + timedelta(seconds=dur),
                        duration_s=round(dur, 1),
                    )
                )
            if rng.random() < 0.6 * level + 0.1:
                begin = start + timedelta(seconds=rng.randint(0, 850))
                dur = rng.uniform(21, 120)
                session.add(
                    StopEvent(
                        video_id=video.id,
                        site_id=site.id,
                        kind=StopKind.pedestrian_linger,
                        object_class=ObjectClass.person,
                        start_ts=begin,
                        end_ts=begin + timedelta(seconds=dur),
                        duration_s=round(dur, 1),
                    )
                )


def main() -> None:
    rng = random.Random(42)
    with Session(engine) as session:
        ensure_admin(session, settings.FIRST_ADMIN_EMAIL, settings.FIRST_ADMIN_PASSWORD)
        wipe_demo(session)
        for client_name, email, full_name, sites in DEMO:
            client = Client(name=client_name)
            session.add(client)
            session.flush()
            session.add(
                User(
                    email=email,
                    hashed_password=get_password_hash(DEMO_PASSWORD),
                    full_name=full_name,
                    role=Role.client,
                    client_id=client.id,
                )
            )
            for site_name, btype, status, scale in sites:
                site = Site(
                    client_id=client.id,
                    name=site_name,
                    business_type=btype,
                    status=status,
                    published_at=utcnow() if status == SiteStatus.published else None,
                )
                session.add(site)
                session.flush()
                seed_site(session, site, scale, rng)
        session.commit()
    print("Demo data ready.")
    print(f"  admin: {settings.FIRST_ADMIN_EMAIL} / {settings.FIRST_ADMIN_PASSWORD}")
    print(f"  clients: ahmad@demo.jo and noor@demo.jo / {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
