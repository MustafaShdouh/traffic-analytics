from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.cv.aggregator import aggregate, interval_start
from app.cv.types import CrossingEvent
from app.models import Direction, ObjectClass

AMMAN = ZoneInfo("Asia/Amman")


def test_interval_alignment() -> None:
    """FR-14: intervals start at :00, :15, :30, :45."""
    ts = datetime(2026, 12, 27, 8, 29, 59, tzinfo=AMMAN)
    assert interval_start(ts) == datetime(2026, 12, 27, 8, 15, tzinfo=AMMAN).astimezone(UTC)


def test_aggregate_counts_per_interval_class_direction() -> None:
    """FR-14: crossings are summed per 15-minute interval, class and direction."""
    start = datetime(2026, 12, 27, 8, 0, tzinfo=AMMAN)

    def c(t: float, d: Direction = Direction.a_to_b, cls: ObjectClass = ObjectClass.car):
        return CrossingEvent(1, cls, d, t, d == Direction.a_to_b)

    counts = aggregate(
        start, [c(10), c(20), c(30, Direction.b_to_a), c(16 * 60), c(40, cls=ObjectClass.person)]
    )
    by = {
        (k.interval_start.astimezone(AMMAN).minute, k.object_class, k.direction): n
        for k, n in counts.items()
    }
    assert by[(0, ObjectClass.car, Direction.a_to_b)] == 2
    assert by[(0, ObjectClass.car, Direction.b_to_a)] == 1
    assert by[(15, ObjectClass.car, Direction.a_to_b)] == 1
    assert by[(0, ObjectClass.person, Direction.a_to_b)] == 1
