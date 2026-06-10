import cv2
import numpy as np
import base64
import logging
from typing import Optional, List, Dict, Any, Callable, AsyncGenerator
from datetime import datetime
import asyncio
import time

from backend.models.detector import WeaponDetector, WeaponClassifier, draw_detections
from backend.pipeline.tracker import ByteTrackWrapper, IOUTracker
from backend.pipeline.threat_engine import (
    compute_threat_score, compute_threat_level, classify_weapon_type,
    compute_crowd_density, check_weapon_in_detections
)
from backend.config import (
    FRAME_WIDTH, FRAME_HEIGHT, FPS_TARGET, JPEG_QUALITY,
    YOLO_MODEL, CONF_THRESHOLD, IOU_THRESHOLD
)
from backend.database import log_incident

logger = logging.getLogger(__name__)


class VideoProcessor:
    def __init__(self, camera_id: str = "CAM-001", source: str = r"c:\Users\XD GAMING\Downloads\video1.mp4", model_path: str = None):
        self.camera_id = camera_id
        self.source = source
        self.detector = WeaponDetector(model_path or YOLO_MODEL, CONF_THRESHOLD, IOU_THRESHOLD)
        self.classifier = WeaponClassifier()
        self.tracker = ByteTrackWrapper()
        self.cap = None
        self.is_running = False
        self._frame_count = 0
        self._weapon_visible_frames = 0
        self._detection_callback: Optional[Callable] = None
        self._alert_callback: Optional[Callable] = None

    def set_callbacks(self, detection_cb: Callable = None, alert_cb: Callable = None):
        self._detection_callback = detection_cb
        self._alert_callback = alert_cb

    def start(self):
        if self.source == "webcam":
            self.cap = cv2.VideoCapture(0)
        elif self.source == "demo":
            self.cap = self._create_demo_source()
        else:
            self.cap = cv2.VideoCapture(self.source)
        if self.cap and not self.cap.isOpened():
            logger.warning("Video source not available, using demo source")
            self.cap = self._create_demo_source()
        self.is_running = True
        self.detector.initialize()
        self.classifier.initialize()
        self.tracker.initialize()
        logger.info(f"Video processor started: camera={self.camera_id}, source={self.source}")

    def stop(self):
        self.is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        logger.info("Video processor stopped")

    def _create_demo_source(self):
        return DemoVideoSource(FRAME_WIDTH, FRAME_HEIGHT, FPS_TARGET)

    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        self._frame_count += 1
        frame_h, frame_w = frame.shape[:2]
        frame_area = frame_h * frame_w
        detections = self.detector.detect(frame)
        has_weapon = check_weapon_in_detections(detections)
        if has_weapon:
            self._weapon_visible_frames += 1
        tracks = self.tracker.update(detections, frame.shape)
        results = []
        for track in tracks:
            weapon_type = classify_weapon_type({"class": track.class_name})
            nearby = compute_crowd_density(detections, frame_area)
            threat_score = compute_threat_score(
                detection={"class": track.class_name, "confidence": track.confidence},
                track_history=track.history,
                nearby_persons=nearby,
                weapon_visible_frames=self._weapon_visible_frames,
                total_frames=self._frame_count
            )
            track.threat_score = threat_score
            track.weapon_class = weapon_type
            if threat_score > track.max_threat:
                track.max_threat = threat_score
            threat_level = compute_threat_level(threat_score)
            results.append({
                "id": track.id,
                "class": track.class_name,
                "confidence": round(track.confidence, 3),
                "bbox": [round(x, 1) for x in track.bbox],
                "threat_level": threat_level,
                "threat_score": threat_score,
                "weapon_type": weapon_type,
            })
            if threat_level in ["HIGH", "CRITICAL"]:
                asyncio.create_task(self._log_detection(track, threat_level, threat_score, weapon_type))
        track_map = self.tracker.get_track_map()
        annotated = draw_detections(frame, detections, track_map)
        annotated = self._add_hud_overlay(annotated, results)
        _, encoded = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
        encoded_b64 = base64.b64encode(encoded.tobytes()).decode('utf-8')
        for r in results:
            if r["threat_level"] in ["HIGH", "CRITICAL"] and self._alert_callback:
                asyncio.create_task(self._alert_callback(r))
        if results and self._detection_callback:
            asyncio.create_task(self._detection_callback(results))
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "image": encoded_b64,
            "detections": results,
            "camera_id": self.camera_id,
            "frame_num": self._frame_count,
        }

    async def _log_detection(self, track, threat_level, threat_score, weapon_type):
        try:
            await log_incident(
                weapon_type=weapon_type,
                threat_level=threat_level,
                threat_score=threat_score,
                person_id=track.id,
                camera_id=self.camera_id,
                confidence=track.confidence,
                bbox=track.bbox
            )
        except Exception as e:
            logger.error(f"Failed to log detection: {e}")

    def _add_hud_overlay(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        h, w = frame.shape[:2]
        for y in range(0, h, 60):
            cv2.line(frame, (0, y), (w, y), (30, 30, 30), 1)
        cv2.rectangle(frame, (0, 0), (w, 28), (10, 10, 10), -1)
        info = f"CAM: {self.camera_id}  |  FPS: {FPS_TARGET}  |  FRAME: {self._frame_count}"
        cv2.putText(frame, info, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
        cv2.rectangle(frame, (0, h-28), (w, h), (10, 10, 10), -1)
        max_threat = max((d["threat_score"] for d in detections), default=0)
        max_level = max((d["threat_level"] for d in detections), default="LOW")
        threat_colors = {
            "LOW": (0, 200, 0),
            "MEDIUM": (0, 200, 200),
            "HIGH": (0, 150, 255),
            "CRITICAL": (0, 0, 255),
        }
        tc = threat_colors.get(max_level, (150, 150, 150))
        status = f"THREAT: {max_level}  |  SCORE: {max_threat}  |  TARGETS: {len(detections)}"
        cv2.putText(frame, status, (10, h-8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, tc, 1)
        bracket_len = 20
        cv2.line(frame, (0, 0), (bracket_len, 0), (255, 176, 0), 2)
        cv2.line(frame, (0, 0), (0, bracket_len), (255, 176, 0), 2)
        cv2.line(frame, (w-1, 0), (w-bracket_len, 0), (255, 176, 0), 2)
        cv2.line(frame, (w-1, 0), (w-1, bracket_len), (255, 176, 0), 2)
        cv2.line(frame, (0, h-1), (bracket_len, h-1), (255, 176, 0), 2)
        cv2.line(frame, (0, h-1), (0, h-bracket_len), (255, 176, 0), 2)
        cv2.line(frame, (w-1, h-1), (w-bracket_len, h-1), (255, 176, 0), 2)
        cv2.line(frame, (w-1, h-1), (w-1, h-bracket_len), (255, 176, 0), 2)
        return frame

    async def stream_generator(self) -> AsyncGenerator[Dict[str, Any], None]:
        self.start()
        frame_delay = 1.0 / FPS_TARGET
        try:
            while self.is_running:
                loop_start = time.time()
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    if hasattr(self.cap, 'is_demo') and self.cap.is_demo:
                        pass
                    else:
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ret, frame = self.cap.read()
                if not ret or frame is None:
                    await asyncio.sleep(0.05)
                    continue
                frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
                result = self.process_frame(frame)
                yield result
                elapsed = time.time() - loop_start
                if elapsed < frame_delay:
                    await asyncio.sleep(frame_delay - elapsed)
        except Exception as e:
            logger.error(f"Stream error: {e}")
        finally:
            self.stop()


class DemoVideoSource:
    def __init__(self, width: int, height: int, fps: int):
        self.width = width
        self.height = height
        self.fps = fps
        self._frame_num = 0
        self._targets = []
        self._init_targets()
        self.is_demo = True

    def _init_targets(self):
        import random
        random.seed(42)
        for i in range(3):
            self._targets.append({
                "id": i + 1,
                "x": random.randint(50, self.width - 150),
                "y": random.randint(50, self.height - 200),
                "w": random.randint(60, 120),
                "h": random.randint(100, 180),
                "dx": random.choice([-3, -2, 2, 3]),
                "dy": random.choice([-2, -1, 1, 2]),
                "class": random.choice(["person", "gun", "knife"]),
                "confidence": random.uniform(0.6, 0.95),
            })

    def isOpened(self):
        return True

    def read(self):
        self._frame_num += 1
        import random
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:] = (8, 8, 12)
        for x in range(0, self.width, 40):
            cv2.line(frame, (x, self.height//2), (x, self.height), (15, 15, 20), 1)
        for y in range(self.height//2, self.height, 30):
            cv2.line(frame, (0, y), (self.width, y), (15, 15, 20), 1)
        cv2.rectangle(frame, (80, 100), (180, 300), (20, 20, 25), -1)
        cv2.rectangle(frame, (90, 110), (170, 290), (12, 12, 16), -1)
        cv2.rectangle(frame, (450, 80), (580, 280), (20, 20, 25), -1)
        cv2.rectangle(frame, (460, 90), (570, 270), (12, 12, 16), -1)
        for _ in range(5):
            lx = random.randint(0, self.width - 1)
            ly = random.randint(0, self.height // 3)
            cv2.circle(frame, (lx, ly), random.randint(1, 3),
                      (random.randint(30, 80), random.randint(30, 80), random.randint(40, 90)), -1)
        for t in self._targets:
            t["x"] += t["dx"]
            t["y"] += t["dy"]
            if t["x"] <= 20 or t["x"] + t["w"] >= self.width - 20:
                t["dx"] *= -1
            if t["y"] <= 20 or t["y"] + t["h"] >= self.height - 20:
                t["dy"] *= -1
            color = {
                "person": (0, 240, 255),
                "gun": (255, 176, 0),
                "knife": (255, 51, 51),
            }.get(t["class"], (150, 150, 150))
            head_y = t["y"] + int(t["h"] * 0.15)
            body_top = head_y + int(t["h"] * 0.15)
            body_bottom = t["y"] + t["h"]
            cv2.ellipse(frame,
                       (t["x"] + t["w"]//2, head_y),
                       (t["w"]//4, t["h"]//8),
                       0, 0, 360, color, -1)
            cv2.rectangle(frame,
                         (t["x"], body_top),
                         (t["x"] + t["w"], body_bottom),
                         color, -1)
            noise = np.random.normal(0, 3, frame.shape).astype(np.int16)
            frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        return True, frame

    def release(self):
        pass

    def set(self, prop, val):
        return True

    def get(self, prop):
        return 0.0
