import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "vehicle_analytics")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

MEDIAMTX_API = os.getenv("MEDIAMTX_API", "http://127.0.0.1:9997").rstrip("/")
MEDIAMTX_RTSP = os.getenv("MEDIAMTX_RTSP", "rtsp://127.0.0.1:8554/cctv")
MEDIAMTX_PATH = "cctv"

BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))

MODELS_DIR = ROOT / "models"
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
YOLO_MODEL = ROOT / os.getenv("YOLO_MODEL", "models/yolov8n.pt")

LINE_Y_RATIO = float(os.getenv("LINE_Y_RATIO", "0.55"))
DETECTION_CONF = float(os.getenv("DETECTION_CONF", "0.25"))
DETECTION_IMGSZ = int(os.getenv("DETECTION_IMGSZ", "640"))

VEHICLE_CLASS_IDS = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)
