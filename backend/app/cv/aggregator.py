"""Turn crossings into 15-minute interval counts (FR-14). Owned by Mustafa.

Intervals are aligned to :00, :15, :30 and :45. Amman's UTC offset is a whole number of
hours, so aligning in UTC gives the same boundaries as aligning in local time.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.cv.types import CrossingEvent
from app.models import Direction, ObjectClass

INTERVAL_S = 15 * 60


@dataclass(frozen=True)
class IntervalKey:
    interval_start: datetime
    object_class: ObjectClass
    direction: Direction
    reachable: bool


def to_datetime(recorded_start: datetime, t: float) -> datetime:
    if recorded_start.tzinfo is None:
        raise ValueError("recorded_start must be timezone-aware")
    return recorded_start + timedelta(seconds=t)


def interval_start(ts: datetime) -> datetime:
    epoch = ts.astimezone(UTC).timestamp()
    return datetime.fromtimestamp(epoch - epoch % INTERVAL_S, tz=UTC)


def aggregate(recorded_start: datetime, crossings: list[CrossingEvent]) -> Counter[IntervalKey]:
    counts: Counter[IntervalKey] = Counter()
    for c in crossings:
        start = interval_start(to_datetime(recorded_start, c.t))
        counts[IntervalKey(start, c.object_class, c.direction, c.reachable)] += 1
    return counts
