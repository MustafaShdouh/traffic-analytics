"""Directional line counting (F4: FR-12, FR-13, FR-14 input). Owned by Mustafa.

Rules (docs/CONTRACT.md glossary and 4.3):
- Each tracked object is followed by its anchor point (bottom-centre of its box).
- Side A = left of the arrow p1 -> p2 as seen on screen, side B = right.
- A change of side is a crossing: A -> B is `a_to_b`, B -> A is `b_to_a`.
- Points inside a small dead band around the line keep the previous side (stops jitter).
- Reversing (FR-13): a crossing waits `reverse_window_s` seconds before it is committed.
  If the same track crosses back inside that window, both crossings are dropped.
- Each track is counted at most once per direction.
- The class of a track is the most common class seen for it (YOLO sometimes flips
  between car and truck from frame to frame).
"""

from collections import Counter
from dataclasses import dataclass, field

from app.cv.geometry import cross, line_length
from app.cv.types import CrossingEvent, Point, TrackObs
from app.models import Direction, ObjectClass, ReachableDirection


@dataclass
class _Pending:
    direction: Direction
    t: float


@dataclass
class _TrackState:
    side: int = 0  # -1 = A, +1 = B, 0 = unknown
    classes: Counter = field(default_factory=Counter)
    pending: _Pending | None = None
    counted: set[Direction] = field(default_factory=set)


class LineCounter:
    def __init__(
        self,
        p1: Point,
        p2: Point,
        reachable_direction: ReachableDirection | str = ReachableDirection.both,
        reverse_window_s: float = 10.0,
        dead_band: float = 0.01,
    ) -> None:
        if line_length(p1, p2) <= 0:
            raise ValueError("The counting line needs two different points.")
        self.p1, self.p2 = p1, p2
        self.reachable_direction = ReachableDirection(reachable_direction)
        self.reverse_window_s = reverse_window_s
        # cross() is scaled by the line length, so compare against dead_band * length
        self._dead = dead_band * line_length(p1, p2)
        self._tracks: dict[int, _TrackState] = {}
        self.events: list[CrossingEvent] = []

    # ------------------------------------------------------------------ public
    def update(self, observations: list[TrackObs], t: float) -> list[CrossingEvent]:
        """Feed one frame. Returns the crossings committed during this call."""
        for obs in observations:
            self._observe(obs)
        return self._commit_due(t)

    def flush(self) -> list[CrossingEvent]:
        """End of video: commit every pending crossing."""
        return self._commit_due(float("inf"))

    def totals(self) -> dict[Direction, int]:
        out = {Direction.a_to_b: 0, Direction.b_to_a: 0}
        for e in self.events:
            out[e.direction] += 1
        return out

    def live_totals(self) -> dict[Direction, int]:
        """Committed plus still-pending crossings (for on-screen display only)."""
        out = self.totals()
        for state in self._tracks.values():
            if state.pending is not None:
                out[state.pending.direction] += 1
        return out

    # ----------------------------------------------------------------- private
    def _side(self, obs: TrackObs) -> int:
        value = cross(obs.anchor, self.p1, self.p2)
        if abs(value) <= self._dead:
            return 0
        return -1 if value < 0 else 1

    def _observe(self, obs: TrackObs) -> None:
        state = self._tracks.setdefault(obs.track_id, _TrackState())
        state.classes[obs.object_class] += 1
        side = self._side(obs)
        if side == 0:
            return
        if state.side == 0:
            state.side = side
            return
        if side == state.side:
            return
        direction = Direction.a_to_b if side == 1 else Direction.b_to_a
        state.side = side
        if state.pending is not None and state.pending.direction != direction:
            # crossed back within the window: a reversing / turning vehicle (FR-13)
            state.pending = None
            return
        if direction in state.counted:
            return
        state.pending = _Pending(direction=direction, t=obs.t)

    def _commit_due(self, now: float) -> list[CrossingEvent]:
        committed: list[CrossingEvent] = []
        for track_id, state in self._tracks.items():
            p = state.pending
            if p is None or now - p.t < self.reverse_window_s:
                continue
            object_class: ObjectClass = state.classes.most_common(1)[0][0]
            event = CrossingEvent(
                track_id=track_id,
                object_class=object_class,
                direction=p.direction,
                t=p.t,
                reachable=self._is_reachable(p.direction),
            )
            state.counted.add(p.direction)
            state.pending = None
            committed.append(event)
        committed.sort(key=lambda e: e.t)
        self.events.extend(committed)
        return committed

    def _is_reachable(self, direction: Direction) -> bool:
        if self.reachable_direction == ReachableDirection.both:
            return True
        return direction.value == self.reachable_direction.value
