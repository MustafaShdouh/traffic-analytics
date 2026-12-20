"""Plain data types shared by the CV modules. No GPU or database imports here."""

from dataclasses import dataclass

from app.models import Direction, ObjectClass, StopKind

Point = tuple[float, float]
Box = tuple[float, float, float, float]  # x1, y1, x2, y2, normalised 0..1


@dataclass(frozen=True)
class TrackObs:
    """One tracked object in one frame. Coordinates are normalised to 0..1."""

    track_id: int
    object_class: ObjectClass
    box: Box
    t: float  # seconds since the start of the video
    conf: float = 1.0

    @property
    def anchor(self) -> Point:
        """Bottom-centre of the box: where the object touches the road."""
        x1, _, x2, y2 = self.box
        return ((x1 + x2) / 2, y2)


@dataclass(frozen=True)
class CrossingEvent:
    track_id: int
    object_class: ObjectClass
    direction: Direction
    t: float
    reachable: bool


@dataclass(frozen=True)
class StopRecord:
    kind: StopKind
    object_class: ObjectClass
    start_t: float
    end_t: float

    @property
    def duration_s(self) -> float:
        return self.end_t - self.start_t
