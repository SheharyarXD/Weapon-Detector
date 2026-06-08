import math
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

THREAT_LOW_MAX = 25
THREAT_MEDIUM_MAX = 50
THREAT_HIGH_MAX = 75


def compute_threat_level(score: int) -> str:
    if score <= THREAT_LOW_MAX:
        return "LOW"
    elif score <= THREAT_MEDIUM_MAX:
        return "MEDIUM"
    elif score <= THREAT_HIGH_MAX:
        return "HIGH"
    return "CRITICAL"


def compute_threat_score(
    detection: Dict[str, Any],
    track_history: List[List[float]],
    nearby_persons: int = 0,
    weapon_visible_frames: int = 0,
    total_frames: int = 1
) -> int:
    confidence = detection.get("confidence", 0)
    weapon_class = detection.get("class", "unknown")
    confidence_score = confidence * 30
    if weapon_class in ["gun", "knife"]:
        proximity_score = 25 * (1 - min(nearby_persons * 0.1, 1.0))
    else:
        proximity_score = 10
    visibility_ratio = min(weapon_visible_frames / max(total_frames, 1), 1.0)
    if weapon_class in ["gun", "knife"]:
        visibility_score = visibility_ratio * 20
    else:
        visibility_score = visibility_ratio * 5
    crowd_score = min(nearby_persons * 3, 15)
    anomaly_score = compute_movement_anomaly(track_history) * 10
    total = confidence_score + proximity_score + visibility_score + crowd_score + anomaly_score
    return min(int(total), 100)


def compute_movement_anomaly(track_history: List[List[float]]) -> float:
    if len(track_history) < 3:
        return 0.0
    velocities = []
    for i in range(1, len(track_history)):
        cx1 = (track_history[i-1][0] + track_history[i-1][2]) / 2
        cy1 = (track_history[i-1][1] + track_history[i-1][3]) / 2
        cx2 = (track_history[i][0] + track_history[i][2]) / 2
        cy2 = (track_history[i][1] + track_history[i][3]) / 2
        velocities.append(math.sqrt((cx2-cx1)**2 + (cy2-cy1)**2))
    if len(velocities) < 2:
        return 0.0
    accelerations = [velocities[i] - velocities[i-1] for i in range(1, len(velocities))]
    if not accelerations:
        return 0.0
    var = sum(a**2 for a in accelerations) / len(accelerations)
    return min(var / 100, 1.0)


def compute_crowd_density(detections: List[Dict[str, Any]], frame_area: float) -> int:
    person_count = sum(1 for d in detections if d.get("class") == "person")
    return person_count


def check_weapon_in_detections(detections: List[Dict[str, Any]]) -> bool:
    return any(d.get("class") in ["gun", "knife"] for d in detections)


def classify_weapon_type(detection: Dict[str, Any]) -> str:
    cls_map = {
        "gun": "handgun",
        "knife": "knife",
        "person": "no_weapon",
    }
    return cls_map.get(detection.get("class", ""), "no_weapon")
