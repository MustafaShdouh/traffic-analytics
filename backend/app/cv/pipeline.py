"""Process one video: frames -> tracks -> crossings + stops (F4, F5). Owned by Mustafa.

Used by the worker (app/worker) and by the command-line tool (app/cv/count_clip.py).
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2

from app.cv.detector import FrameTracker
from app.cv.line_counter import LineCounter
from app.cv.stop_detector import StopDetector
from app.cv.types import CrossingEvent, StopRecord, TrackObs
from app.cv.video_io import InvalidVideoError


@dataclass(frozen=True)
class StopSettings:
    stop_min_s: float = 60
    stop_max_s: float = 1800
    linger_s: float = 20


@dataclass
class PipelineResult:
    crossings: list[CrossingEvent] = field(default_factory=list)
    stops: list[StopRecord] = field(default_factory=list)
    frames_processed: int = 0
    video_seconds: float = 0.0
    wall_seconds: float = 0.0

    @property
    def processed_fps(self) -> float:
        return self.frames_processed / self.wall_seconds if self.wall_seconds > 0 else 0.0


def build_counters(
    calibration: dict, stops: StopSettings
) -> tuple[LineCounter, StopDetector | None]:
    line = calibration["line"]
    counter = LineCounter(
        tuple(line["p1"]), tuple(line["p2"]), calibration.get("reachable_direction", "both")
    )
    zone = calibration.get("stop_zone")
    detector = None
    if zone:
        detector = StopDetector(
            [tuple(p) for p in zone], stops.stop_min_s, stops.stop_max_s, stops.linger_s
        )
    return counter, detector


def process_video(
    path: Path,
    calibration: dict,
    tracker: FrameTracker,
    stops: StopSettings = StopSettings(),
    frame_stride: int = 2,
    progress: Callable[[int], None] | None = None,
    on_frame: Callable[[Any, list[TrackObs], LineCounter], None] | None = None,
) -> PipelineResult:
    """Run the whole pipeline. `progress` gets 0-100; `on_frame` is for drawing/debugging."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise InvalidVideoError(f"Cannot open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    counter, stop_detector = build_counters(calibration, stops)
    result = PipelineResult()
    started = time.perf_counter()
    last_pct = -1
    index = -1
    t = 0.0
    try:
        while True:
            ok = cap.grab()  # cheap: skips decoding frames we don't use
            if not ok:
                break
            index += 1
            if index % frame_stride:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                break
            pos_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            t = pos_ms / 1000 if pos_ms and pos_ms > 0 else index / fps
            observations = tracker.track(frame, t)
            counter.update(observations, t)
            if stop_detector:
                stop_detector.update(observations, t)
            if on_frame:
                on_frame(frame, observations, counter)
            result.frames_processed += 1
            if progress and total:
                pct = min(99, int(100 * index / total))
                if pct >= last_pct + 2:
                    progress(pct)
                    last_pct = pct
    finally:
        cap.release()
    counter.flush()
    result.crossings = sorted(counter.events, key=lambda e: e.t)
    if stop_detector:
        result.stops = sorted(stop_detector.flush(t), key=lambda s: s.start_t)
    result.video_seconds = t
    result.wall_seconds = time.perf_counter() - started
    if progress:
        progress(100)
    return result


# ----------------------------------------------------------------- drawing
COLORS = {
    "person": (60, 180, 75),
    "car": (255, 140, 0),
    "truck": (0, 80, 255),
    "bus": (200, 0, 200),
    "motorcycle": (0, 200, 255),
    "bicycle": (255, 255, 0),
}


def draw_overlay(
    frame: Any, observations: list[TrackObs], calibration: dict, counter: LineCounter
) -> Any:
    """Boxes, the counting line with A/B labels, the stop zone and running totals."""
    h, w = frame.shape[:2]

    def px(p: tuple[float, float]) -> tuple[int, int]:
        return int(p[0] * w), int(p[1] * h)

    zone = calibration.get("stop_zone")
    if zone:
        import numpy as np

        pts = np.array([px(tuple(p)) for p in zone], dtype=np.int32)
        cv2.polylines(frame, [pts], True, (0, 220, 220), 2)
    p1, p2 = px(tuple(calibration["line"]["p1"])), px(tuple(calibration["line"]["p2"]))
    cv2.arrowedLine(frame, p1, p2, (0, 0, 255), 3, tipLength=0.03)
    mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    norm = max(1.0, (dx * dx + dy * dy) ** 0.5)
    nx, ny = dy / norm, -dx / norm  # left normal on screen
    for label, sgn in (("A", 1), ("B", -1)):
        pos = (int(mid[0] + sgn * nx * 40) - 10, int(mid[1] + sgn * ny * 40) + 10)
        cv2.putText(frame, label, pos, cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
    for o in observations:
        x1, y1, x2, y2 = o.box
        color = COLORS.get(o.object_class.value, (255, 255, 255))
        cv2.rectangle(frame, px((x1, y1)), px((x2, y2)), color, 2)
        cv2.putText(
            frame,
            f"{o.object_class.value} #{o.track_id}",
            px((x1, y1 - 0.01)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2,
        )
    totals = counter.live_totals()
    text = f"A->B: {totals['a_to_b']}   B->A: {totals['b_to_a']}"
    cv2.rectangle(frame, (10, 10), (330, 50), (0, 0, 0), -1)
    cv2.putText(frame, text, (20, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return frame
