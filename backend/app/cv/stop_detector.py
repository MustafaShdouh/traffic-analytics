"""Stop detection near the site (F5: FR-16, FR-17, FR-18, FR-19). Owned by Mustafa.

Vehicles
- A vehicle is "stopped" while its anchor is inside the stop zone and has moved less than
  `stationary_dist` (normalised) during the last `stationary_window_s` seconds.
- A stop episode ends when the vehicle moves or leaves the zone, or when its track has been
  lost for longer than `reassoc_window_s`.
- Only episodes lasting between stop_min_s and stop_max_s are recorded (FR-16). Longer ones
  are parked cars (FR-17); shorter ones are traffic queues.
- Re-association (FR-19, our own rule): trackers lose a parked car when something passes in
  front of it, and give it a new ID when it is visible again. If a new stationary vehicle
  appears within `reassoc_window_s` with box overlap (IoU) >= `reassoc_iou` with a lost
  stopped vehicle, it continues the same stop instead of starting a new one.

Pedestrians
- A person inside the stop zone for more than linger_s seconds is one "linger" event
  (FR-18), recorded when they leave or their track ends.
"""

from collections import deque
from dataclasses import dataclass, field

from app.cv.geometry import distance, iou, point_in_polygon
from app.cv.types import Box, Point, StopRecord, TrackObs
from app.models import VEHICLE_CLASSES, ObjectClass, StopKind


@dataclass
class _Episode:
    object_class: ObjectClass
    start_t: float
    last_t: float
    box: Box


@dataclass
class _VehicleTrack:
    history: deque = field(default_factory=deque)  # (t, anchor)
    episode: _Episode | None = None
    last_t: float = 0.0


@dataclass
class _PersonTrack:
    enter_t: float | None = None
    last_inside_t: float = 0.0
    last_t: float = 0.0


class StopDetector:
    def __init__(
        self,
        zone: list[Point],
        stop_min_s: float = 60,
        stop_max_s: float = 1800,
        linger_s: float = 20,
        stationary_dist: float = 0.02,
        stationary_window_s: float = 2.0,
        reassoc_window_s: float = 30.0,
        reassoc_iou: float = 0.5,
        person_lost_s: float = 3.0,
    ) -> None:
        if len(zone) < 3:
            raise ValueError("The stop zone needs at least 3 points.")
        self.zone = zone
        self.stop_min_s, self.stop_max_s, self.linger_s = stop_min_s, stop_max_s, linger_s
        self.stationary_dist = stationary_dist
        self.stationary_window_s = stationary_window_s
        self.reassoc_window_s = reassoc_window_s
        self.reassoc_iou = reassoc_iou
        self.person_lost_s = person_lost_s
        self._vehicles: dict[int, _VehicleTrack] = {}
        self._lost: list[_Episode] = []  # stopped vehicles whose track disappeared
        self._people: dict[int, _PersonTrack] = {}
        self.records: list[StopRecord] = []

    # ------------------------------------------------------------------ public
    def update(self, observations: list[TrackObs], t: float) -> None:
        seen: set[int] = set()
        for obs in observations:
            seen.add(obs.track_id)
            if obs.object_class == ObjectClass.person:
                self._update_person(obs)
            elif obs.object_class in VEHICLE_CLASSES:
                self._update_vehicle(obs)
        self._handle_missing(seen, t)

    def flush(self, t_end: float) -> list[StopRecord]:
        """End of video: close every open episode."""
        for track in self._vehicles.values():
            if track.episode:
                self._close_vehicle(track.episode, track.episode.last_t)
                track.episode = None
        for ep in self._lost:
            self._close_vehicle(ep, ep.last_t)
        self._lost.clear()
        for track in self._people.values():
            self._close_person(track)
        return self.records

    # --------------------------------------------------------------- vehicles
    def _is_stationary(self, track: _VehicleTrack, t: float, anchor: Point) -> float | None:
        """If stationary, return the time the stillness started; otherwise None."""
        hist = track.history
        hist.append((t, anchor))
        while hist and t - hist[0][0] > self.stationary_window_s * 1.5:
            hist.popleft()
        if not hist or t - hist[0][0] < self.stationary_window_s:
            return None
        if all(distance(anchor, a) <= self.stationary_dist for _, a in hist):
            return hist[0][0]
        return None

    def _update_vehicle(self, obs: TrackObs) -> None:
        track = self._vehicles.setdefault(obs.track_id, _VehicleTrack())
        track.last_t = obs.t
        inside = point_in_polygon(obs.anchor, self.zone)
        still_since = self._is_stationary(track, obs.t, obs.anchor) if inside else None
        if inside and still_since is not None:
            if track.episode is None:
                track.episode = self._take_lost_episode(obs) or _Episode(
                    object_class=obs.object_class,
                    start_t=still_since,
                    last_t=obs.t,
                    box=obs.box,
                )
            track.episode.last_t = obs.t
            track.episode.box = obs.box
        elif track.episode is not None:
            self._close_vehicle(track.episode, track.episode.last_t)
            track.episode = None
        if not inside:
            track.history.clear()

    def _take_lost_episode(self, obs: TrackObs) -> _Episode | None:
        best, best_iou = None, self.reassoc_iou
        for ep in self._lost:
            if obs.t - ep.last_t > self.reassoc_window_s:
                continue
            overlap = iou(ep.box, obs.box)
            if overlap >= best_iou:
                best, best_iou = ep, overlap
        if best is not None:
            self._lost.remove(best)
        return best

    def _close_vehicle(self, ep: _Episode, end_t: float) -> None:
        duration = end_t - ep.start_t
        if self.stop_min_s <= duration <= self.stop_max_s:
            self.records.append(
                StopRecord(StopKind.vehicle_stop, ep.object_class, ep.start_t, end_t)
            )

    # ----------------------------------------------------------------- people
    def _update_person(self, obs: TrackObs) -> None:
        track = self._people.setdefault(obs.track_id, _PersonTrack())
        track.last_t = obs.t
        if point_in_polygon(obs.anchor, self.zone):
            if track.enter_t is None:
                track.enter_t = obs.t
            track.last_inside_t = obs.t
        elif track.enter_t is not None:
            self._close_person(track)

    def _close_person(self, track: _PersonTrack) -> None:
        if track.enter_t is not None and track.last_inside_t - track.enter_t > self.linger_s:
            self.records.append(
                StopRecord(
                    StopKind.pedestrian_linger,
                    ObjectClass.person,
                    track.enter_t,
                    track.last_inside_t,
                )
            )
        track.enter_t = None

    # ------------------------------------------------------------- bookkeeping
    def _handle_missing(self, seen: set[int], t: float) -> None:
        for track_id in [k for k in self._vehicles if k not in seen]:
            track = self._vehicles[track_id]
            if track.episode is not None:
                self._lost.append(track.episode)  # may be picked up by a new ID (FR-19)
            if track.episode is not None or t - track.last_t > self.reassoc_window_s:
                del self._vehicles[track_id]
        still_lost = []
        for ep in self._lost:
            if t - ep.last_t > self.reassoc_window_s:
                self._close_vehicle(ep, ep.last_t)
            else:
                still_lost.append(ep)
        self._lost = still_lost
        for track_id in [k for k in self._people if k not in seen]:
            track = self._people[track_id]
            if t - track.last_t > self.person_lost_s:
                self._close_person(track)
                del self._people[track_id]
