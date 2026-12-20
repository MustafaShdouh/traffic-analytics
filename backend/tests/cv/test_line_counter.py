import pytest

from app.cv.line_counter import LineCounter
from app.models import Direction, ObjectClass
from tests.cv.helpers import feed, move

# Horizontal line, arrow pointing right: A = above (top of screen), B = below
P1, P2 = (0.0, 0.5), (1.0, 0.5)


def test_crossing_a_to_b() -> None:
    """FR-12: crossing from A (top) to B (bottom) is one a_to_b crossing with its class."""
    lc = LineCounter(P1, P2)
    feed(lc, move(1, (0.5, 0.2), (0.5, 0.8), 0, 3))
    lc.flush()
    assert len(lc.events) == 1
    e = lc.events[0]
    assert e.direction == Direction.a_to_b and e.object_class == ObjectClass.car
    assert 1.0 < e.t < 2.0


def test_crossing_b_to_a() -> None:
    """FR-12: the opposite way is b_to_a."""
    lc = LineCounter(P1, P2)
    feed(lc, move(1, (0.5, 0.8), (0.5, 0.2), 0, 3))
    lc.flush()
    assert [e.direction for e in lc.events] == [Direction.b_to_a]


def test_no_crossing_when_staying_on_one_side() -> None:
    lc = LineCounter(P1, P2)
    feed(lc, move(1, (0.1, 0.2), (0.9, 0.3), 0, 3))
    lc.flush()
    assert lc.events == []


def test_reversing_within_window_is_dropped() -> None:
    """FR-13: crossing and coming back within 10 s cancels both crossings."""
    lc = LineCounter(P1, P2, reverse_window_s=10)
    path = move(1, (0.5, 0.3), (0.5, 0.7), 0, 2) + move(1, (0.5, 0.7), (0.5, 0.3), 3, 5)
    feed(lc, path)
    lc.flush()
    assert lc.events == []


def test_coming_back_after_window_counts_both() -> None:
    """FR-13: after the 10 s window, two real crossings are kept."""
    lc = LineCounter(P1, P2, reverse_window_s=10)
    path = move(1, (0.5, 0.3), (0.5, 0.7), 0, 2) + move(1, (0.5, 0.7), (0.5, 0.3), 20, 22)
    feed(lc, path)
    lc.flush()
    assert [e.direction for e in lc.events] == [Direction.a_to_b, Direction.b_to_a]


def test_jitter_on_line_counts_once() -> None:
    """A box wobbling around the line must not be counted many times."""
    lc = LineCounter(P1, P2)
    ys = [0.3, 0.495, 0.505, 0.498, 0.503, 0.7, 0.8]
    feed(lc, [move(1, (0.5, y), (0.5, y), i, i)[0] for i, y in enumerate(ys)])
    lc.flush()
    assert len(lc.events) == 1


def test_majority_class_wins() -> None:
    """A track seen as car most of the time is a car even if one frame said truck."""
    lc = LineCounter(P1, P2)
    path = move(1, (0.5, 0.2), (0.5, 0.8), 0, 3)
    path[5] = move(
        1,
        (0.5, path[5].anchor[1]),
        (0.5, path[5].anchor[1]),
        path[5].t,
        path[5].t,
        cls=ObjectClass.truck,
    )[0]
    feed(lc, path)
    lc.flush()
    assert lc.events[0].object_class == ObjectClass.car


@pytest.mark.parametrize(
    ("reachable", "expected"),
    [
        ("a_to_b", [True, False]),
        ("b_to_a", [False, True]),
        ("both", [True, True]),
    ],
)
def test_reachable_flag(reachable: str, expected: list[bool]) -> None:
    """FR-27 input: crossings in the reachable direction are marked reachable."""
    lc = LineCounter(P1, P2, reachable)
    feed(lc, move(1, (0.3, 0.2), (0.3, 0.8), 0, 3) + move(2, (0.7, 0.8), (0.7, 0.2), 0, 3))
    lc.flush()
    by_dir = {e.direction: e.reachable for e in lc.events}
    assert [by_dir[Direction.a_to_b], by_dir[Direction.b_to_a]] == expected


def test_many_tracks_are_counted_separately() -> None:
    lc = LineCounter(P1, P2)
    tracks = []
    for i in range(5):
        tracks += move(
            i, (0.1 + i * 0.15, 0.2), (0.1 + i * 0.15, 0.8), i, i + 2, cls=ObjectClass.person
        )
    feed(lc, tracks)
    lc.flush()
    assert lc.totals() == {Direction.a_to_b: 5, Direction.b_to_a: 0}
