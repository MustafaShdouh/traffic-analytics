"""Video upload, first frame, calibration (admin only). Owned by Adam (F3).

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md section 5.4.

Endpoints:
- POST   /sites/{site_id}/videos          multipart: file + recorded_start
- GET    /sites/{site_id}/videos
- GET    /videos/{video_id}/first-frame   image/jpeg
- PUT    /videos/{video_id}/calibration
Use app.services.storage.save_upload and app.cv.video_io.probe_video / first_frame_jpeg.
"""

from fastapi import APIRouter

router = APIRouter(tags=["videos"])
