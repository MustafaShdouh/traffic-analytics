"""video_io works on a tiny generated clip (no GPU needed)."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.cv.video_io import InvalidVideoError, first_frame_jpeg, probe_video


def _make_clip(path: Path, frames: int = 30, fps: float = 10.0) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for i in range(frames):
        writer.write(np.full((48, 64, 3), i * 8 % 255, dtype=np.uint8))
    writer.release()


def test_probe_video(tmp_path: Path) -> None:
    clip = tmp_path / "clip.mp4"
    _make_clip(clip)
    meta = probe_video(clip)
    assert (meta.width, meta.height) == (64, 48)
    assert meta.fps == pytest.approx(10.0)
    assert meta.duration_s == pytest.approx(3.0, abs=0.2)
    assert first_frame_jpeg(clip)[:2] == b"\xff\xd8"


def test_invalid_video(tmp_path: Path) -> None:
    """FR-8: a file that is not a video is rejected."""
    bad = tmp_path / "bad.mp4"
    bad.write_text("not a video")
    with pytest.raises(InvalidVideoError):
        probe_video(bad)
