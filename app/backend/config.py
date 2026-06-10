import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
FRAMES_DIR = DATA_DIR / "frames"
LABELS_DIR = DATA_DIR / "labels"
UPLOADS_DIR = DATA_DIR / "uploads"
DATASETS_DIR = BASE_DIR.parent / "datasets"
MODELS_DIR = BASE_DIR / "models" / "weights"

for d in [DATA_DIR, FRAMES_DIR, LABELS_DIR, UPLOADS_DIR, DATASETS_DIR, MODELS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

DB_PATH = str(DATA_DIR / "sentinel.db")

YOLO_MODEL = os.environ.get("YOLO_MODEL", "yolov8n.pt")
YOLO_CUSTOM_MODEL = str(MODELS_DIR / "weapon_detector.pt")
CONF_THRESHOLD = float(os.environ.get("CONF_THRESHOLD", "0.25"))
IOU_THRESHOLD = float(os.environ.get("IOU_THRESHOLD", "0.45"))

FRAME_WIDTH = 720
FRAME_HEIGHT = 1024
FPS_TARGET = 60
JPEG_QUALITY = 70

THREAT_LOW_MAX = 25
THREAT_MEDIUM_MAX = 50
THREAT_HIGH_MAX = 75

WEAPON_CLASSES = ["handgun", "rifle", "knife", "no_weapon"]
DETECTION_CLASSES = ["person", "gun", "knife"]

TRACK_MAX_AGE = 30
TRACK_MIN_HITS = 3
TRACK_IOU_THRESHOLD = 0.3

CAMERA_SOURCES = {
    "CAM-001": "Lobby Main Entrance",
    "CAM-002": "Parking Garage Level 1",
    "CAM-003": "Elevator Bank A",
    "CAM-004": "Server Room Corridor",
    "CAM-005": "Rooftop Access",
}

CLASS_COLORS = {
    "person": (0, 240, 255),
    "gun": (255, 176, 0),
    "knife": (255, 51, 51),
    "handgun": (255, 176, 0),
    "rifle": (255, 100, 0),
}
