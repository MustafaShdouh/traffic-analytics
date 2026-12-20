# Member Brief: Mustafa

CV pipeline, worker, database, live preview (F4, F5, F8, F9) and team lead · v1.0, 20 Dec 2026


# Status

Your part is written and tested. It's on your PC in `Desktop\gp\traffic-analytics`, on top of the skeleton you pushed.

| Area | Files | State |
|---|---|---|
| Counting by class and direction, reachable side, reversing cancel (F4) | `backend/app/cv/line_counter.py`, `geometry.py`, `types.py` | Done, 12 unit tests |
| Stop detection, pedestrian lingering, lost-track reconnection (F5) | `backend/app/cv/stop_detector.py` | Done, 8 unit tests |
| 15-minute aggregation (FR-14) | `backend/app/cv/aggregator.py` | Done, 2 unit tests |
| YOLO26 + ByteTrack wrapper | `backend/app/cv/detector.py`, `tracker_bytetrack.yaml` | Done, real-model test |
| Whole pipeline + annotated video + command-line tool | `backend/app/cv/pipeline.py`, `count_clip.py` | Done |
| Worker: claim job, process, save, delete video, retention, crash recovery (F4, F8) | `backend/app/worker/` | Done, 5 tests with a fake tracker |
| Live preview (F9) | `backend/app/api/routes/preview.py`, `frontend/src/features/preview/LivePreviewPage.tsx` | Done, 2 tests; webcam not tested yet |

I ran the real YOLO26s model through the worker on a short test video (CPU, no GPU here). It found and tracked the people, counted 3 crossings by direction, saved them as interval counts and deleted the video. All 38 backend tests pass, and the frontend builds.

# One-time setup on your PC (Windows, no WSL)

Run everything natively on Windows. A webcam isn't reachable from WSL, and the PyTorch CUDA build for Windows works fine.

1. Update the NVIDIA driver (GeForce Experience or nvidia.com). The CUDA 13.2 build of PyTorch needs a recent driver.
2. Install Docker Desktop, uv (`powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`) and Node.js 22.
3. In `traffic-analytics`: `copy .env.example .env`, then `docker compose up -d db`.
4. In `backend`, run:
   - `uv lock`. This refreshes the lock file with the Windows CUDA build of PyTorch. I couldn't do it from here because the PyTorch download site is blocked in my environment. **Commit the new `uv.lock` in your first PR**, so the others don't each create their own.
   - `uv sync --group cv`
   - `uv run python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"`. It should print `True NVIDIA GeForce RTX 2060 SUPER`. If it prints `False`, update the driver. If that doesn't help, change `cu132` to `cu130` in `pyproject.toml` and repeat `uv lock` and `uv sync --group cv`.
   - `uv run alembic upgrade head`
   - `uv run python -m app.scripts.seed_demo`

The first run downloads `yolo26s.pt` (about 20 MB) automatically.

# Running your part

| What | Command (in `backend`) |
|---|---|
| API | `uv run fastapi dev app/main.py` |
| Worker (separate terminal) | `uv run python -m app.worker` (add `--once` to process one job and stop) |
| Count a clip from the command line | `uv run python -m app.cv.count_clip clip.mp4 --line 0.05,0.6,0.95,0.55 --zone 0.55,0.7,0.95,0.7,0.95,0.98,0.55,0.98 --out annotated.mp4` |
| Tests | `uv run pytest -m "not gpu"` |
| Real-model test | PowerShell: `$env:TEST_CLIP="C:\path\clip.mp4"; uv run pytest -m gpu -s` |
| Live preview | Start the API, log in as admin, open **Live preview** in the sidebar, press Start |

`count_clip` prints counts per class and direction, the stops, and the speed. With `--out` it writes a video with boxes, the A/B line and running totals. Use it to:
- measure NFR-6 (processing speed): write down the fps for the report
- check errors by eye
- run the accuracy evaluation

# How it works (for Chapter 3 and the Q&A)

1. **Frames:** OpenCV reads the video and the pipeline uses every 2nd frame (`--stride`). Timestamps come from the video itself, not the frame number.
2. **Detection and tracking:** YOLO26s finds person, bicycle, car, motorcycle, bus and truck. ByteTrack gives each object an ID. Our `track_buffer` is 90 frames, about 6 seconds, instead of the default 30. That way a car hidden behind a bus keeps its ID.
3. **Anchor point:** each box is followed by its bottom-centre, where it touches the road, not its centre.
4. **LineCounter (our rules):**
   - side A is left of the arrow and side B is right
   - a dead band around the line stops jitter from being counted
   - a crossing waits 10 seconds and is dropped if the same object comes back (reversing, FR-13)
   - each object counts at most once per direction
   - its class is the majority vote over all frames (YOLO flips between car and truck)
5. **StopDetector (our rules):**
   - a vehicle is stopped when its anchor is inside the stop zone and has moved less than 2% of the frame in 2 seconds
   - 1 to 30 minutes is a customer stop, longer is parked
   - if the tracker loses a stopped car and a new ID appears in the same place within 30 seconds (box overlap of 0.5 or more), it is the same stop (FR-19)
   - a person inside the zone for more than 20 seconds is one linger event
6. **Aggregator:** crossings are summed into 15-minute intervals per class and direction.
7. **Worker:**
   - claims the oldest queued job with `FOR UPDATE SKIP LOCKED`
   - writes progress about every 2%
   - deletes old results for that video first, so re-runs never duplicate
   - saves everything in one transaction
   - deletes the video unless the site keeps videos for 7 days
   - marks failures with the reason
   - on start-up, marks jobs left "running" by a crash as failed

# Your remaining tasks

| When | Task |
|---|---|
| Now | Branch `mustafa/f4-cv-pipeline`, commit everything I added plus the new `uv.lock`, open a PR, let CI pass, merge |
| This week | Record or get 2 to 3 short daytime clips (webcam, building CCTV, Adam's shop). Run `count_clip` with `--out` and check the line and zone placement |
| 27–31 Dec | Accuracy evaluation: two people count 10–15 minutes of each clip by class and direction. Compare with `count_clip`. Try `yolo26s` vs `yolo26m` and `--imgsz 640` vs `960`. Pick the best, set `CV_MODEL` in `.env`. Record the table for the report |
| Every day | Review and merge the others' PRs (only green CI). Check they only touched their own files |
| 1–3 Jan | Integration: upload a real clip in Adam's pages, process it with the worker, check Ali's dashboard, publish, log in as the client. Test the live preview with your webcam |
| 4–7 Jan | UML from code: `uv run pyreverse -o puml -p traffic app/models.py app/cv` (install with `uv add --dev pylint`). Sequence diagrams for upload→process, dashboard view, publish. State machines for Job and Site |

# If something goes wrong

| Problem | Fix |
|---|---|
| `torch.cuda.is_available()` is False | Update the driver; check that `uv sync --group cv` took torch from the `pytorch-cuda` index (`uv pip show torch` should mention `+cu132`) |
| Live preview gives 503 | The API was started without the `cv` group. Run `uv sync --group cv` and restart |
| Live preview gives 409 | Another tab still has the stream open. Close it and wait a few seconds |
| Worker is slow | Use `--stride 3`, or export a TensorRT engine later (see research file 03) |
| Too many or too few counts | Run `count_clip --out` and watch the video. Move the line to the middle of the road, away from the frame edges, or try `yolo26m` |
