"""Worker end to end with a fake tracker (no GPU): job -> results in the database."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import numpy as np
import pytest
from sqlmodel import Session, func, select

from app.cv.types import TrackObs
from app.models import (
    BusinessType,
    Client,
    Crossing,
    IntervalCount,
    Job,
    JobStatus,
    ObjectClass,
    Site,
    StopEvent,
    Video,
)
from app.worker.runner import claim_next_job, recover_stuck_jobs, run_job
from tests.cv.helpers import box_at

CALIBRATION = {
    "line": {"p1": [0.0, 0.5], "p2": [1.0, 0.5]},
    "reachable_direction": "a_to_b",
    "stop_zone": [[0.5, 0.6], [0.9, 0.6], [0.9, 0.95], [0.5, 0.95]],
}


class FakeTracker:
    """Car 1 drives down across the line; person 2 walks up across it."""

    def track(self, frame, t: float) -> list[TrackObs]:  # noqa: ANN001
        y = 0.2 + 0.6 * min(1.0, t / 2.0)
        return [
            TrackObs(1, ObjectClass.car, box_at(0.3, y), t),
            TrackObs(2, ObjectClass.person, box_at(0.7, 1.0 - y), t),
        ]


def make_clip(path: Path, seconds: float = 3, fps: float = 10) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for _ in range(int(seconds * fps)):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()


@pytest.fixture
def queued_job(session: Session, tmp_path: Path) -> Job:
    client = Client(name="Worker Test")
    session.add(client)
    session.commit()
    site = Site(client_id=client.id, name="W1", business_type=BusinessType.cafe)
    session.add(site)
    session.commit()
    clip = tmp_path / "clip.mp4"
    make_clip(clip)
    video = Video(
        site_id=site.id,
        original_filename="clip.mp4",
        file_path=str(clip),
        recorded_start=datetime(2026, 12, 27, 8, 0, tzinfo=ZoneInfo("Asia/Amman")),
        duration_s=3,
        fps=10,
        width=64,
        height=48,
        calibration=CALIBRATION,
    )
    session.add(video)
    session.commit()
    job = Job(video_id=video.id)
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def count(session: Session, model) -> int:  # noqa: ANN001
    return session.exec(select(func.count()).select_from(model)).one()


def test_job_runs_and_saves_results(session: Session, queued_job: Job) -> None:
    """FR-12, FR-14, FR-30: results are saved per interval and the video file is deleted."""
    job_id = claim_next_job(session)
    assert job_id == queued_job.id
    job = run_job(session, job_id, FakeTracker, frame_stride=1)
    assert job.status == JobStatus.done, job.error
    assert job.progress == 100
    crossings = session.exec(select(Crossing)).all()
    assert sorted((c.object_class.value, c.direction.value, c.reachable) for c in crossings) == [
        ("car", "a_to_b", True),
        ("person", "b_to_a", False),
    ]
    assert count(session, IntervalCount) == 2
    video = session.get(Video, job.video_id)
    assert video.processed_at is not None
    assert video.file_path is None and video.deleted_at is not None


def test_rerun_does_not_duplicate(session: Session, queued_job: Job) -> None:
    """NFR-7 / FR-23: a second run replaces the results instead of adding to them."""
    site = session.get(Site, session.get(Video, queued_job.video_id).site_id)
    site.retain_videos = True  # keep the file so it can be re-run
    session.add(site)
    session.commit()
    run_job(session, claim_next_job(session), FakeTracker, frame_stride=1)
    session.add(Job(video_id=queued_job.video_id))
    session.commit()
    run_job(session, claim_next_job(session), FakeTracker, frame_stride=1)
    assert count(session, Crossing) == 2
    assert count(session, IntervalCount) == 2
    assert session.get(Video, queued_job.video_id).file_path is not None


def test_failure_is_recorded(session: Session, queued_job: Job) -> None:
    """NFR-7: a failing job is marked failed with the reason, and can be re-run."""

    class Broken:
        def track(self, frame, t):  # noqa: ANN001
            raise RuntimeError("GPU exploded")

    job = run_job(session, claim_next_job(session), Broken)
    assert job.status == JobStatus.failed
    assert "GPU exploded" in job.error
    assert session.get(Video, queued_job.video_id).file_path is not None
    assert count(session, StopEvent) == 0


def test_no_job_to_claim(session: Session) -> None:
    assert claim_next_job(session) is None


def test_stuck_jobs_are_recovered(session: Session, queued_job: Job) -> None:
    claim_next_job(session)
    assert recover_stuck_jobs(session) == 1
    session.refresh(queued_job)
    assert queued_job.status == JobStatus.failed
