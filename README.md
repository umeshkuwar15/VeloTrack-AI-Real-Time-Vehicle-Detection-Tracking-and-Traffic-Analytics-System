# VeloTrack AI — Real-Time Vehicle Analytics Pipeline

Internship assignment (Elansol Technologies): ingest live video, detect and track vehicles, classify color, count line crossings, store events in PostgreSQL, and show analytics on a React dashboard.

## Hardware note

This development laptop is **Intel i5-10310U + Intel UHD Graphics (no NVIDIA GPU)**.

- Local inference is **YOLOv8n on CPU** plus a SORT-style tracker and HSV color classifier.
- That path is **not** NVIDIA DeepStream. DeepStream configs live in `deepstream/` for a later GPU host.

## Architecture

```
CCTV RTSP or FFmpeg publish
        → MediaMTX (:8554 RTSP, :8888 HLS, :9997 API)
        → CPU pipeline (detect → track → color → line count)
        → PostgreSQL `vehicle_analytics.crossing_events`
        → React dashboard (polls APIs + MJPEG previews)
```

Uploaded MP4 files skip MediaMTX and use the **same** detection / tracking / color / counting code.

## Prerequisites

- Python 3.12
- Node.js 18+
- FFmpeg
- MediaMTX (already in `mediamtx/`)
- PostgreSQL 16+ binaries (used to run a local cluster on port **5433** so it does not collide with an existing server on 5432)

## Setup

1. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` (default local cluster password is `velotrack`).

2. If `pgdata/` does not exist yet, initialize and start PostgreSQL:

```powershell
$pgBin = "C:\Program Files\PostgreSQL\18\bin"
Set-Content -Path pgpass.txt -Value "velotrack" -NoNewline
& "$pgBin\initdb.exe" -D .\pgdata -U postgres --auth=scram-sha-256 --pwfile=pgpass.txt -E UTF8 --no-locale
Remove-Item pgpass.txt
& "$pgBin\pg_ctl.exe" -D .\pgdata -l .\pgdata\logfile -o "-p 5433" start
```

3. Create the database and table:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
python backend\setup_database.py
```

4. Start MediaMTX (from repo root):

```powershell
.\mediamtx\mediamtx.exe .\mediamtx\mediamtx.yml
```

Optional: publish a looped MP4 as a live camera:

```powershell
ffmpeg -re -stream_loop -1 -i traffic.mp4 -an -c:v libx264 -preset ultrafast -tune zerolatency -f rtsp rtsp://127.0.0.1:8554/cctv
```

Confirm in VLC: `rtsp://127.0.0.1:8554/cctv`

5. Start the API:

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

6. Start the dashboard:

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173

## Dashboard usage

- **Live camera:** paste a CCTV RTSP URL. The backend points MediaMTX path `cctv` at that URL and reads `rtsp://127.0.0.1:8554/cctv`. If FFmpeg is already publishing to `cctv`, use that same local URL (the backend will not create a pull loop).
- **Test video:** upload an MP4, then Process video. Each crossing is stored once per direction change.

Analytics come only from PostgreSQL rows created by real line-crossing events.

## Project layout

- `mediamtx/` — MediaMTX broker
- `backend/pipeline/` — shared CPU detection pipeline
- `backend/app.py` — FastAPI
- `deepstream/` — NVIDIA-only configs (not used on this PC)
- `frontend/` — React dashboard
