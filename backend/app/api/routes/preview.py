"""Live webcam preview (admin only). Owned by Mustafa (F9, FR-34). Contract section 5.6.

GET /preview/token   -> short-lived token (an <img> tag cannot send the login header)
GET /preview/stream  -> MJPEG stream with boxes, the counting line and running counts

The stream runs YOLO in the API process, so only one viewer at a time is allowed.
"""

import threading
import time
from collections.abc import Iterator
from datetime import timedelta

import cv2
import jwt
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlmodel import SQLModel

from app.api.deps import AdminUser
from app.core.config import settings
from app.core.security import ALGORITHM
from app.cv.line_counter import LineCounter
from app.cv.pipeline import draw_overlay
from app.models import utcnow

router = APIRouter(tags=["preview"])

TOKEN_SECONDS = 60
# A horizontal line across the middle of the picture; people walking up/down get counted.
PREVIEW_CALIBRATION = {
    "line": {"p1": [0.05, 0.6], "p2": [0.95, 0.6]},
    "reachable_direction": "both",
    "stop_zone": None,
}
_busy = threading.Lock()


class PreviewToken(SQLModel):
    token: str
    expires_in: int


@router.get("/preview/token", response_model=PreviewToken)
def preview_token(admin: AdminUser) -> PreviewToken:
    payload = {
        "sub": str(admin.id),
        "type": "preview",
        "exp": utcnow() + timedelta(seconds=TOKEN_SECONDS),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)
    return PreviewToken(token=token, expires_in=TOKEN_SECONDS)


def _frames(camera: int, max_fps: float = 15.0) -> Iterator[bytes]:
    from app.cv.detector import YoloTracker  # heavy import, only when streaming

    try:
        tracker = YoloTracker(settings.CV_MODEL, settings.CV_DEVICE)
        cap = cv2.VideoCapture(camera)
        if not cap.isOpened():
            raise RuntimeError(f"Camera {camera} could not be opened.")
        counter = LineCounter((0.05, 0.6), (0.95, 0.6), "both", reverse_window_s=2.0)
        started = time.perf_counter()
        last = 0.0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            now = time.perf_counter()
            if now - last < 1 / max_fps:
                continue
            last = now
            t = now - started
            observations = tracker.track(frame, t)
            counter.update(observations, t)
            draw_overlay(frame, observations, PREVIEW_CALIBRATION, counter)
            fps_text = f"{1 / max(1e-3, time.perf_counter() - now):.0f} fps"
            cv2.putText(
                frame,
                fps_text,
                (frame.shape[1] - 120, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2,
            )
            ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ok:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n"
    finally:
        if "cap" in locals():
            cap.release()
        _busy.release()


@router.get("/preview/stream")
def preview_stream(token: str = Query(...), camera: int = Query(0, ge=0, le=9)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "preview":
            raise jwt.InvalidTokenError
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired preview token") from None
    try:
        import ultralytics  # noqa: F401
    except ImportError:
        raise HTTPException(
            status_code=503, detail="Live preview needs the CV packages: uv sync --group cv"
        ) from None
    if not _busy.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="The preview is already open somewhere.")
    return StreamingResponse(
        _frames(camera), media_type="multipart/x-mixed-replace; boundary=frame"
    )
