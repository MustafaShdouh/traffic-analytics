"""Start the worker:  uv run python -m app.worker  [--once] [--poll 2] [--stride 2]

Needs the cv packages (`uv sync --group cv`) and, for good speed, an NVIDIA GPU
(CV_DEVICE=0 in .env; use CV_DEVICE=cpu without one). Run only ONE worker per GPU.
"""

import argparse
import logging
import time

from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine
from app.cv.detector import YoloTracker
from app.worker.runner import claim_next_job, cleanup_retained_videos, recover_stuck_jobs, run_job


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--once", action="store_true", help="process at most one job, then exit")
    ap.add_argument("--poll", type=float, default=2.0, help="seconds between checks")
    ap.add_argument("--stride", type=int, default=2, help="process every Nth frame")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("worker")

    def make_tracker() -> YoloTracker:
        return YoloTracker(settings.CV_MODEL, settings.CV_DEVICE)

    with Session(engine) as session:
        if n := recover_stuck_jobs(session):
            log.warning("marked %d interrupted job(s) as failed", n)
    log.info(
        "worker started (model=%s, device=%s); waiting for jobs",
        settings.CV_MODEL,
        settings.CV_DEVICE,
    )
    last_cleanup = 0.0
    while True:
        with Session(engine) as session:
            if time.time() - last_cleanup > 3600:
                if n := cleanup_retained_videos(session):
                    log.info("deleted %d video(s) past the retention period", n)
                last_cleanup = time.time()
            job_id = claim_next_job(session)
            if job_id is not None:
                run_job(session, job_id, make_tracker, frame_stride=args.stride)
        if args.once and job_id is not None:
            break
        if job_id is None:
            time.sleep(args.poll)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
