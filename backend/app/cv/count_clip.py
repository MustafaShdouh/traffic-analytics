"""Count a clip from the command line (milestone M1 and the accuracy evaluation).

    uv run python -m app.cv.count_clip clip.mp4 --line 0.05,0.6,0.95,0.55
    uv run python -m app.cv.count_clip clip.mp4 --line 0.05,0.6,0.95,0.55 \
        --zone 0.55,0.7,0.95,0.7,0.95,0.98,0.55,0.98 --out annotated.mp4 --model yolo26m.pt

Prints counts per class and direction, stops, and the processing speed. With --out it also
writes an annotated video (boxes, line, totals) - useful for checking errors by eye.
"""

import argparse
from collections import Counter
from pathlib import Path

import cv2

from app.core.config import settings
from app.cv.detector import YoloTracker
from app.cv.pipeline import StopSettings, draw_overlay, process_video


def _floats(text: str) -> list[float]:
    return [float(v) for v in text.split(",")]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--line", required=True, help="x1,y1,x2,y2 normalised 0..1")
    ap.add_argument("--zone", help="x1,y1,x2,y2,x3,y3,... stop zone polygon")
    ap.add_argument("--reachable", default="both", choices=["a_to_b", "b_to_a", "both"])
    ap.add_argument("--model", default=settings.CV_MODEL)
    ap.add_argument("--device", default=settings.CV_DEVICE)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--stride", type=int, default=2, help="process every Nth frame")
    ap.add_argument("--out", type=Path, help="write an annotated video here")
    args = ap.parse_args()

    x1, y1, x2, y2 = _floats(args.line)
    zone_vals = _floats(args.zone) if args.zone else []
    calibration = {
        "line": {"p1": [x1, y1], "p2": [x2, y2]},
        "reachable_direction": args.reachable,
        "stop_zone": [zone_vals[i : i + 2] for i in range(0, len(zone_vals), 2)] or None,
    }
    tracker = YoloTracker(args.model, args.device, imgsz=args.imgsz)

    writer = None
    on_frame = None
    if args.out:
        cap = cv2.VideoCapture(str(args.video))
        fps = (cap.get(cv2.CAP_PROP_FPS) or 25.0) / args.stride
        size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        cap.release()
        writer = cv2.VideoWriter(str(args.out), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)

        def on_frame(frame, observations, counter):  # type: ignore[no-untyped-def]
            writer.write(draw_overlay(frame, observations, calibration, counter))

    result = process_video(
        args.video,
        calibration,
        tracker,
        StopSettings(),
        args.stride,
        progress=lambda p: print(f"\r{p:3d}%", end="", flush=True),
        on_frame=on_frame,
    )
    if writer:
        writer.release()
    print()
    table = Counter((c.object_class.value, c.direction.value) for c in result.crossings)
    print(f"{'class':<12}{'a_to_b':>8}{'b_to_a':>8}")
    for cls in sorted({k[0] for k in table}):
        print(f"{cls:<12}{table[(cls, 'a_to_b')]:>8}{table[(cls, 'b_to_a')]:>8}")
    print(f"total crossings: {len(result.crossings)}   stops/lingers: {len(result.stops)}")
    for s in result.stops:
        print(
            f"  {s.kind.value:<18} {s.object_class.value:<8} "
            f"{s.start_t:7.1f}s -> {s.end_t:7.1f}s ({s.duration_s:.0f}s)"
        )
    speed = result.video_seconds / result.wall_seconds if result.wall_seconds else 0
    print(
        f"processed {result.frames_processed} frames at {result.processed_fps:.1f} fps "
        f"({speed:.1f}x real time)"
    )


if __name__ == "__main__":
    main()
