"""Processing jobs (admin only). Owned by Adam (F3, F6). The worker itself is Mustafa's.

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md section 5.4.

Endpoints:
- POST   /videos/{video_id}/jobs   (calls app.services.jobs.enqueue_job; also used for re-runs)
- GET    /videos/{video_id}/jobs
- GET    /jobs/{job_id}
Map CalibrationMissingError / VideoUnavailableError -> 400 and JobConflictError -> 409.
"""

from fastapi import APIRouter

router = APIRouter(tags=["jobs"])
