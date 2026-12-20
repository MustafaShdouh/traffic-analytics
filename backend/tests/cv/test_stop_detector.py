from app.cv.stop_detector import StopDetector
from app.models import ObjectClass, StopKind
from tests.cv.helpers import feed, move, stay

ZONE = [(0.5, 0.6), (0.9, 0.6), (0.9, 0.95), (0.5, 0.95)]
SPOT = (0.7, 0.8)  # inside the zone


def detector(**kw) -> StopDetector:
    return StopDetector(ZONE, stop_min_s=60, stop_max_s=1800, linger_s=20, **kw)


def test_vehicle_stop_recorded() -> None:
    """FR-16: a car still in the zone for 5 minutes is one customer stop of ~5 min."""
    sd = detector()
    feed(
        sd,
        move(1, (0.2, 0.8), SPOT, 0, 5)
        + stay(1, SPOT, 5, 305)
        + move(1, SPOT, (0.2, 0.9), 306, 310),
    )
    recs = sd.flush(310)
    assert len(recs) == 1
    assert recs[0].kind == StopKind.vehicle_stop
    assert 295 <= recs[0].duration_s <= 302


def test_short_stop_is_ignored() -> None:
    """FR-16: under 60 s (traffic queue) is not a stop."""
    sd = detector()
    feed(sd, stay(1, SPOT, 0, 30) + move(1, SPOT, (0.2, 0.9), 31, 35))
    assert sd.flush(35) == []


def test_parked_car_is_not_a_stop() -> None:
    """FR-17: over 30 minutes counts as parked, not as a stop."""
    sd = detector()
    feed(sd, stay(1, SPOT, 0, 2000, fps=0.5))
    assert sd.flush(2000) == []


def test_car_outside_zone_is_ignored() -> None:
    sd = detector()
    feed(sd, stay(1, (0.2, 0.3), 0, 300))
    assert sd.flush(300) == []


def test_lost_track_is_reconnected() -> None:
    """FR-19: the track is lost for 10 s and comes back with a new ID: still one stop."""
    sd = detector()
    feed(sd, stay(1, SPOT, 0, 100) + stay(2, SPOT, 110, 200) + move(2, SPOT, (0.2, 0.9), 201, 205))
    recs = sd.flush(205)
    assert len(recs) == 1
    assert 195 <= recs[0].duration_s <= 202


def test_lost_too_long_gives_two_episodes() -> None:
    """FR-19: after more than 30 s the stop is closed; a new one starts."""
    sd = detector()
    feed(sd, stay(1, SPOT, 0, 100) + stay(2, SPOT, 160, 260))
    recs = sd.flush(260)
    assert len(recs) == 2


def test_pedestrian_linger() -> None:
    """FR-18: a person in the zone for over 20 s is one interest event."""
    sd = detector()
    feed(
        sd,
        move(5, (0.55, 0.7), (0.85, 0.75), 0, 30, cls=ObjectClass.person)
        + move(5, (0.85, 0.75), (0.3, 0.4), 31, 35, cls=ObjectClass.person),
    )
    recs = sd.flush(35)
    assert [r.kind for r in recs] == [StopKind.pedestrian_linger]


def test_pedestrian_passing_is_not_linger() -> None:
    sd = detector()
    feed(sd, move(5, (0.4, 0.8), (0.95, 0.8), 0, 5, cls=ObjectClass.person))
    assert sd.flush(5) == []
