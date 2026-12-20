"""Video file storage. Owned by Mustafa. Contract section 6.3.

Videos are only ever stored on the local machine (NFR-11) under settings.VIDEO_DIR.
"""

import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlmodel import Session

from app.core.config import settings
from app.models import Video, utcnow

CHUNK_SIZE = 1024 * 1024  # 1 MB


def save_upload(upload: UploadFile, site_id: int) -> Path:
    """Stream an uploaded file to disk in chunks and return its path."""
    suffix = Path(upload.filename or "").suffix.lower()
    target_dir = settings.VIDEO_DIR / f"site_{site_id}"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{uuid.uuid4().hex}{suffix}"
    with target.open("wb") as out:
        shutil.copyfileobj(upload.file, out, CHUNK_SIZE)
    return target


def delete_video_file(session: Session, video: Video) -> None:
    """Delete the video file from disk and mark the row (FR-30). Does not commit."""
    if video.file_path:
        Path(video.file_path).unlink(missing_ok=True)
    video.file_path = None
    video.deleted_at = utcnow()
    session.add(video)
