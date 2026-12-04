import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from config import MEDIAMTX_RTSP, UPLOAD_DIR
from db import fetch_summary, init_schema
from mediamtx_client import mediamtx_health, reset_to_publisher, set_live_source
from pipeline.engine import VideoEngine

ALLOWED_VIDEO = {".mp4", ".avi", ".mkv", ".mov"}

app = FastAPI(title="Vehicle Analytics API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
engine = VideoEngine()
db_ready = False
db_startup_error = None


class LiveStartRequest(BaseModel):
    rtsp_url: str = Field(..., min_length=7)


@app.on_event("startup")
def on_startup():
    global db_ready, db_startup_error
    try:
        init_schema()
        db_ready = True
        db_startup_error = None
    except Exception as exc:
        db_ready = False
        db_startup_error = str(exc)


@app.get("/api/health")
def health():
    db_ok = db_ready
    db_error = db_startup_error
    if db_ok:
        try:
            fetch_summary()
        except Exception as exc:
            db_ok = False
            db_error = str(exc)
    mtx_ok = True
    mtx_error = None
    try:
        mediamtx_health()
    except Exception as exc:
        mtx_ok = False
        mtx_error = str(exc)
    return {
        "api": True,
        "postgres": db_ok,
        "postgres_error": db_error,
        "mediamtx": mtx_ok,
        "mediamtx_error": mtx_error,
        "inference": "cpu_yolo",
        "deepstream": False,
    }


@app.get("/api/status")
def status():
    return engine.get_status()


@app.post("/api/live/start")
def live_start(body: LiveStartRequest):
    rtsp_url = body.rtsp_url.strip()
    if not rtsp_url.lower().startswith("rtsp://"):
        raise HTTPException(status_code=400, detail="URL must start with rtsp://")
    local = MEDIAMTX_RTSP.rstrip("/")
    if rtsp_url.rstrip("/") == local:
        # FFmpeg (or another publisher) is already feeding MediaMTX path cctv.
        engine.start(MEDIAMTX_RTSP, "LIVE_CAMERA", loop=False)
        return {"ok": True, "mode": "LIVE_CAMERA", "pipeline_source": MEDIAMTX_RTSP, "mediamtx": "publisher"}
    try:
        set_live_source(rtsp_url)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"MediaMTX rejected the source: {exc}") from exc
    engine.start(MEDIAMTX_RTSP, "LIVE_CAMERA", loop=False)
    return {"ok": True, "mode": "LIVE_CAMERA", "pipeline_source": MEDIAMTX_RTSP, "camera": rtsp_url}


@app.post("/api/live/stop")
def live_stop():
    engine.stop()
    try:
        reset_to_publisher()
    except Exception:
        pass
    return {"ok": True}


@app.post("/api/video/upload")
async def video_upload(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_VIDEO:
        raise HTTPException(status_code=400, detail="Upload an MP4 (or AVI/MKV/MOV) video file")
    dest = UPLOAD_DIR / "test_video.mp4"
    contents = await file.read()
    if len(contents) < 1000:
        raise HTTPException(status_code=400, detail="File is too small to be a valid video")
    dest.write_bytes(contents)
    return {"ok": True, "filename": file.filename, "path": str(dest), "bytes": len(contents)}


@app.post("/api/video/process")
def video_process():
    dest = UPLOAD_DIR / "test_video.mp4"
    if not dest.exists():
        raise HTTPException(status_code=400, detail="Upload a video first")
    engine.start(str(dest), "TEST_VIDEO", loop=False)
    return {"ok": True, "mode": "TEST_VIDEO", "source": str(dest)}


@app.post("/api/process/stop")
def process_stop():
    engine.stop()
    return {"ok": True}


@app.get("/api/analytics")
def analytics():
    try:
        return fetch_summary()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


def _mjpeg(which):
    boundary = b"--frame"
    while True:
        frame = engine.get_jpeg(which)
        if frame:
            yield boundary + b"\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        time.sleep(0.05)


@app.get("/api/stream/original")
def stream_original():
    return StreamingResponse(_mjpeg("original"), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/api/stream/processed")
def stream_processed():
    return StreamingResponse(_mjpeg("processed"), media_type="multipart/x-mixed-replace; boundary=frame")
