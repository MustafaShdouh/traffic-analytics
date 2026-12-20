"""Build fake tracks for CV tests (no GPU, no video)."""

from app.cv.types import TrackObs
from app.models import ObjectClass


def box_at(x: float, y: float, w: float = 0.06, h: float = 0.06) -> tuple:
    """A box whose bottom-centre (anchor) is at (x, y)."""
    return (x - w / 2, y - h, x + w / 2, y)


def obs(
    track_id: int, x: float, y: float, t: float, cls: ObjectClass = ObjectClass.car
) -> TrackObs:
    return TrackObs(track_id=track_id, object_class=cls, box=box_at(x, y), t=t)


def move(
    track_id: int,
    start: tuple,
    end: tuple,
    t0: float,
    t1: float,
    fps: float = 10,
    cls: ObjectClass = ObjectClass.car,
) -> list[TrackObs]:
    """Observations of one object moving in a straight line from start to end."""
    n = max(1, int((t1 - t0) * fps))
    out = []
    for i in range(n + 1):
        f = i / n
        out.append(
            obs(
                track_id,
                start[0] + (end[0] - start[0]) * f,
                start[1] + (end[1] - start[1]) * f,
                t0 + (t1 - t0) * f,
                cls,
            )
        )
    return out


def stay(
    track_id: int,
    at: tuple,
    t0: float,
    t1: float,
    fps: float = 2,
    cls: ObjectClass = ObjectClass.car,
) -> list[TrackObs]:
    n = max(1, int((t1 - t0) * fps))
    return [obs(track_id, at[0], at[1], t0 + (t1 - t0) * i / n, cls) for i in range(n + 1)]


def feed(component, observations: list[TrackObs]) -> None:
    """Group observations by time and feed them frame by frame."""
    frames: dict[float, list[TrackObs]] = {}
    for o in observations:
        frames.setdefault(round(o.t, 3), []).append(o)
    for t in sorted(frames):
        component.update(frames[t], t)
