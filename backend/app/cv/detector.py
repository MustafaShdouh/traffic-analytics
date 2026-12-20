"""YOLO26 + ByteTrack wrapper. Owned by Mustafa (F4).

Needs the `cv` dependency group (`uv sync --group cv`). Everything else in app/cv works
without it, so tests and teammates never need a GPU.
"""

from pathlib import Path
from typing import Any, Protocol

from app.cv.types import TrackObs
from app.models import ObjectClass

# COCO class ids used by the pretrained YOLO weights
COCO_TO_CLASS: dict[int, ObjectClass] = {
    0: ObjectClass.person,
    1: ObjectClass.bicycle,
    2: ObjectClass.car,
    3: ObjectClass.motorcycle,
    5: ObjectClass.bus,
    7: ObjectClass.truck,
}
TRACKER_CFG = str(Path(__file__).with_name("tracker_bytetrack.yaml"))


class FrameTracker(Protocol):
    """Anything that turns a frame into tracked objects (the real detector or a test fake)."""

    def track(self, frame: Any, t: float) -> list[TrackObs]: ...


class CVNotInstalledError(RuntimeError):
    pass


class YoloTracker:
    """One instance per video or stream: the tracker keeps state between frames."""

    def __init__(
        self, model: str = "yolo26s.pt", device: str = "0", conf: float = 0.25, imgsz: int = 640
    ) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:  # pragma: no cover - depends on the install
            raise CVNotInstalledError(
                "The CV packages are not installed. Run: uv sync --group cv"
            ) from exc
        self.model = YOLO(model)
        self.device = device
        self.conf = conf
        self.imgsz = imgsz

    def track(self, frame: Any, t: float) -> list[TrackObs]:
        h, w = frame.shape[:2]
        result = self.model.track(
            frame,
            persist=True,
            tracker=TRACKER_CFG,
            classes=list(COCO_TO_CLASS),
            conf=self.conf,
            imgsz=self.imgsz,
            device=self.device,
            verbose=False,
        )[0]
        boxes = result.boxes
        if boxes is None or boxes.id is None:
            return []
        out: list[TrackObs] = []
        for (x1, y1, x2, y2), tid, cls, conf in zip(
            boxes.xyxy.tolist(),
            boxes.id.int().tolist(),
            boxes.cls.int().tolist(),
            boxes.conf.tolist(),
            strict=True,
        ):
            object_class = COCO_TO_CLASS.get(cls)
            if object_class is None:
                continue
            out.append(
                TrackObs(
                    track_id=tid,
                    object_class=object_class,
                    box=(x1 / w, y1 / h, x2 / w, y2 / h),
                    t=t,
                    conf=conf,
                )
            )
        return out
