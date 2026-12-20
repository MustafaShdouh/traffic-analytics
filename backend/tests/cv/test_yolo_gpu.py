"""Real YOLO26 + ByteTrack on a real clip. Needs `uv sync --group cv` and a video:

    set TEST_CLIP=C:\\path\\to\\clip.mp4      (PowerShell: $env:TEST_CLIP="...")
    uv run pytest -m gpu

Skipped in CI and when TEST_CLIP is not set.
"""

import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.gpu

CLIP = os.environ.get("TEST_CLIP")


@pytest.mark.skipif(not CLIP, reason="set TEST_CLIP to a traffic video to run this test")
def test_real_clip_produces_tracks_and_crossings() -> None:
    """FR-10, FR-11, FR-12: the real detector finds, tracks and counts objects."""
    pytest.importorskip("ultralytics")
    from app.core.config import settings
    from app.cv.detector import YoloTracker
    from app.cv.pipeline import process_video

    calibration = {
        "line": {"p1": [0.0, 0.5], "p2": [1.0, 0.5]},
        "reachable_direction": "both",
        "stop_zone": None,
    }
    result = process_video(
        Path(CLIP), calibration, YoloTracker(settings.CV_MODEL, settings.CV_DEVICE)
    )
    assert result.frames_processed > 0
    assert len(result.crossings) > 0
    print(f"{len(result.crossings)} crossings at {result.processed_fps:.1f} fps")
