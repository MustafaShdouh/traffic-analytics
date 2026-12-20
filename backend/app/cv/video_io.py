"""Reading video files with OpenCV. Owned by Mustafa. Contract section 6.3.

No GPU needed: teammates can call these functions on any machine.
"""

from dataclasses import dataclass
from pathlib import Path

import cv2


@dataclass(frozen=True)
class VideoMeta:
    fps: float
    frame_count: int
    duration_s: float
    width: int
    height: int


class InvalidVideoError(Exception):
    """The file cannot be opened as a video, or has no frames."""


def probe_video(path: Path) -> VideoMeta:
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise InvalidVideoError("The file could not be opened as a video.")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        ok, _ = cap.read()
        if not ok or fps <= 0 or width <= 0 or height <= 0:
            raise InvalidVideoError("The video has no readable frames.")
        duration_s = frame_count / fps if frame_count > 0 else 0.0
        return VideoMeta(
            fps=fps, frame_count=frame_count, duration_s=duration_s, width=width, height=height
        )
    finally:
        cap.release()


def first_frame_jpeg(path: Path, at_s: float = 1.0) -> bytes:
    """A JPEG of the frame at `at_s` seconds (or the first frame if the video is shorter)."""
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise InvalidVideoError("The file could not be opened as a video.")
        cap.set(cv2.CAP_PROP_POS_MSEC, at_s * 1000)
        ok, frame = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = cap.read()
        if not ok:
            raise InvalidVideoError("The video has no readable frames.")
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            raise InvalidVideoError("Could not encode the frame.")
        return buf.tobytes()
    finally:
        cap.release()
