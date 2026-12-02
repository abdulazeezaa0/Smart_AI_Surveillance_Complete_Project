import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MODEL_PATH = os.getenv("MODEL_PATH", "yolo11n.pt")
CAMERA_SOURCE = os.getenv("CAMERA_SOURCE", "0")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.45"))
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "30"))
INACTIVITY_SECONDS = int(os.getenv("INACTIVITY_SECONDS", "30"))
FALL_CONFIRM_FRAMES = int(os.getenv("FALL_CONFIRM_FRAMES", "8"))
VIDEO_ANALYSIS_FRAME_SKIP = max(1, int(os.getenv("VIDEO_ANALYSIS_FRAME_SKIP", "4")))

# Demo zone: x1, y1, x2, y2. Coordinates are scaled to the current frame.
ZONE_X1 = 0.60
ZONE_Y1 = 0.10
ZONE_X2 = 0.98
ZONE_Y2 = 0.90

PERSON_CLASS_ID = 0
