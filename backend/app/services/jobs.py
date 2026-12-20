"""Creating processing jobs. Owned by Mustafa. Contract section 6.3.

Routes call `enqueue_job`; the worker (app/worker) picks the job up from the table.
"""

from sqlmodel import Session, select

from app.models import Job, JobStatus, Video


class CalibrationMissingError(Exception):
    """The video has no counting line yet."""


class JobConflictError(Exception):
    """A job for this video is already queued or running."""


class VideoUnavailableError(Exception):
    """The video file was already deleted, so it cannot be processed again."""


def active_job(session: Session, video_id: int) -> Job | None:
    return session.exec(
        select(Job).where(
            Job.video_id == video_id,
            Job.status.in_([JobStatus.queued, JobStatus.running]),  # type: ignore[union-attr]
        )
    ).first()


def enqueue_job(session: Session, video: Video) -> Job:
    """Queue a (re-)run for this video and commit. Raises one of the errors above."""
    if not video.file_path:
        raise VideoUnavailableError("The video file was deleted after processing.")
    if not video.calibration or not video.calibration.get("line"):
        raise CalibrationMissingError("Draw the counting line before processing.")
    if active_job(session, video.id) is not None:
        raise JobConflictError("This video is already queued or being processed.")
    job = Job(video_id=video.id, status=JobStatus.queued)
    session.add(job)
    session.commit()
    session.refresh(job)
    return job
