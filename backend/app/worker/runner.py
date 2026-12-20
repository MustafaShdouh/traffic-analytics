"""Job processing (contract section 6.4). Owned by Mustafa (F4, F5, F8).

1. Claim the oldest queued job (FOR UPDATE SKIP LOCKED) -> running.
2. Delete this video's old results, so a re-run never duplicates (NFR-7, FR-23).
3. Run the CV pipeline, writing progress about every 2 %.
4. In one transaction: insert crossings, interval counts and stop events, set
   video.processed_at, mark the job done.
5. Delete the video file unless the site keeps videos for 7 days (FR-30, FR-31).
6. On any error: mark the job failed with the message and keep the file for a re-run.
"""

import logging
import traceback
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

from sqlalchemy import text
from sqlmodel import Session, delete, select

from app.core.config import settings
from app.cv.aggregator import aggregate, to_datetime
from app.cv.detector import FrameTracker
from app.cv.pipeline import PipelineResult, StopSettings, process_video
from app.models import (
    Crossing,
    IntervalCount,
    Job,
    JobStatus,
    Site,
    StopEvent,
    Video,
    utcnow,
)
from app.services.storage import delete_video_file

log = logging.getLogger("worker")

TrackerFactory = Callable[[], FrameTracker]

CLAIM_SQL = text(
    """
    UPDATE job SET status = 'running', started_at = now(), progress = 0, error = NULL
    WHERE id = (
        SELECT id FROM job WHERE status = 'queued'
        ORDER BY created_at, id
        FOR UPDATE SKIP LOCKED
        LIMIT 1
    )
    RETURNING id
    """
)


def claim_next_job(session: Session) -> int | None:
    row = session.execute(CLAIM_SQL).first()
    session.commit()
    return row[0] if row else None


def _set_progress(engine, job_id: int, pct: int) -> None:  # type: ignore[no-untyped-def]
    with Session(engine) as s:
        job = s.get(Job, job_id)
        if job is not None:
            job.progress = pct
            s.add(job)
            s.commit()


def clear_results(session: Session, video_id: int) -> None:
    for model in (Crossing, IntervalCount, StopEvent):
        session.exec(delete(model).where(model.video_id == video_id))  # type: ignore[arg-type]


def save_results(session: Session, video: Video, result: PipelineResult) -> None:
    start = video.recorded_start
    session.add_all(
        Crossing(
            video_id=video.id,
            site_id=video.site_id,
            ts=to_datetime(start, c.t),
            track_id=c.track_id,
            object_class=c.object_class,
            direction=c.direction,
            reachable=c.reachable,
        )
        for c in result.crossings
    )
    session.add_all(
        IntervalCount(
            video_id=video.id,
            site_id=video.site_id,
            interval_start=key.interval_start,
            object_class=key.object_class,
            direction=key.direction,
            reachable=key.reachable,
            count=n,
        )
        for key, n in aggregate(start, result.crossings).items()
    )
    session.add_all(
        StopEvent(
            video_id=video.id,
            site_id=video.site_id,
            kind=s.kind,
            object_class=s.object_class,
            start_ts=to_datetime(start, s.start_t),
            end_ts=to_datetime(start, s.end_t),
            duration_s=round(s.duration_s, 1),
        )
        for s in result.stops
    )


def run_job(
    session: Session, job_id: int, make_tracker: TrackerFactory, frame_stride: int = 2
) -> Job:
    """Process a job that is already `running` (claimed). Never raises for job errors."""
    engine = session.get_bind()
    job = session.get(Job, job_id)
    assert job is not None
    video = session.get(Video, job.video_id)
    site = session.get(Site, video.site_id) if video else None
    try:
        if video is None or site is None:
            raise RuntimeError("The video or its site no longer exists.")
        if not video.file_path or not Path(video.file_path).exists():
            raise RuntimeError("The video file is missing, so it cannot be processed.")
        if not video.calibration or not video.calibration.get("line"):
            raise RuntimeError("The video has no counting line.")
        log.info("job %s: processing video %s (%s)", job_id, video.id, video.original_filename)
        result = process_video(
            Path(video.file_path),
            video.calibration,
            make_tracker(),
            StopSettings(site.stop_min_s, site.stop_max_s, site.linger_s),
            frame_stride=frame_stride,
            progress=lambda pct: _set_progress(engine, job_id, pct),
        )
        session.refresh(job)
        clear_results(session, video.id)
        save_results(session, video, result)
        video.processed_at = utcnow()
        job.status = JobStatus.done
        job.progress = 100
        job.processed_fps = round(result.processed_fps, 1)
        job.finished_at = utcnow()
        session.add_all([video, job])
        if not site.retain_videos:
            delete_video_file(session, video)
        session.commit()
        log.info(
            "job %s: done, %d crossings, %d stops, %.1f fps",
            job_id,
            len(result.crossings),
            len(result.stops),
            result.processed_fps,
        )
    except Exception as exc:  # noqa: BLE001 - any failure must end up on the job row
        session.rollback()
        log.error("job %s failed: %s\n%s", job_id, exc, traceback.format_exc())
        job = session.get(Job, job_id)
        assert job is not None
        job.status = JobStatus.failed
        job.error = str(exc)[:1000] or exc.__class__.__name__
        job.finished_at = utcnow()
        session.add(job)
        session.commit()
    session.refresh(job)
    return job


def cleanup_retained_videos(session: Session) -> int:
    """Delete kept videos older than VIDEO_RETENTION_DAYS (FR-31). Returns how many."""
    cutoff = utcnow() - timedelta(days=settings.VIDEO_RETENTION_DAYS)
    videos = session.exec(
        select(Video).where(Video.file_path.is_not(None), Video.uploaded_at < cutoff)  # type: ignore[union-attr]
    ).all()
    for video in videos:
        delete_video_file(session, video)
    session.commit()
    return len(videos)


def recover_stuck_jobs(session: Session) -> int:
    """Jobs left `running` by a crashed worker are marked failed so they can be re-run."""
    jobs = session.exec(select(Job).where(Job.status == JobStatus.running)).all()
    for job in jobs:
        job.status = JobStatus.failed
        job.error = "The worker stopped while processing. Run it again."
        job.finished_at = utcnow()
        session.add(job)
    session.commit()
    return len(jobs)
