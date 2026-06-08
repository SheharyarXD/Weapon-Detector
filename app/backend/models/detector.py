import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
import os

logger = logging.getLogger(__name__)

WEAPON_CLASS_MAP = {
    0: "person",
    1: "gun",
    2: "knife",
}

CLASS_COLORS = {
    "person": (0, 240, 255),
    "gun": (255, 176, 0),
    "knife": (255, 51, 51),
}


class WeaponDetector:
    def __init__(self, model_path: str = None, conf_threshold: float = 0.25, iou_threshold: float = 0.45):
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.model = None
        self.model_path = model_path
        self.device = "cpu"
        self._initialized = False
        self._detection_count = 0
        self._class_names = []

    def initialize(self):
        if self._initialized:
            return
        try:
            from ultralytics import YOLO
            if self.model_path and os.path.exists(self.model_path):
                self.model = YOLO(self.model_path)
                logger.info(f"Custom YOLO model loaded from {self.model_path}")
            else:
                self.model = YOLO("yolov8n.pt")
                logger.info(f"YOLOv8n pretrained model loaded")
            self._class_names = self.model.names if hasattr(self.model, 'names') else {}
            logger.info(f"Model classes: {self._class_names}")
            self._initialized = True
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self._init_fallback()

    def _init_fallback(self):
        self._hog = cv2.HOGDescriptor()
        self._hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        self._initialized = True
        logger.info("Using fallback HOG detector")

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        self.initialize()
        detections = []
        if self.model is not None:
            try:
                results = self.model(frame, conf=self.conf_threshold, iou=self.iou_threshold, verbose=False)
                for result in results:
                    boxes = result.boxes
                    if boxes is not None:
                        for box in boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            x1, y1, x2, y2 = map(float, box.xyxy[0])
                            class_name = self._map_class(cls_id)
                            if class_name:
                                detections.append({
                                    "class": class_name,
                                    "confidence": round(conf, 3),
                                    "bbox": [x1, y1, x2, y2],
                                    "class_id": cls_id,
                                })
                self._detection_count += len(detections)
            except Exception as e:
                logger.error(f"YOLO detection error: {e}")
        if not detections and hasattr(self, '_hog'):
            detections = self._hog_detect(frame)
        return detections

    def detect_with_segmentation(self, frame: np.ndarray) -> Tuple[List[Dict[str, Any]], Optional[np.ndarray]]:
        detections = self.detect(frame)
        return detections, None

    def _map_class(self, coco_class_id: int) -> Optional[str]:
        if isinstance(self._class_names, dict) and len(self._class_names) > 3:
            name = self._class_names.get(coco_class_id, "")
            if "gun" in name.lower() or "weapon" in name.lower() or "pistol" in name.lower():
                return "gun"
            elif "knife" in name.lower():
                return "knife"
            elif "person" in name.lower() or name == "":
                return "person"
            return name
        coco_map = {0: "person"}
        if coco_class_id == 0:
            return "person"
        return coco_map.get(coco_class_id)

    def _hog_detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        detections = []
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            boxes, weights = self._hog.detectMultiScale(gray, winStride=(8, 8))
            for (x, y, w, h), conf in zip(boxes, weights):
                detections.append({
                    "class": "person",
                    "confidence": round(min(abs(conf) / 2, 0.99), 3),
                    "bbox": [float(x), float(y), float(x+w), float(y+h)],
                    "class_id": 0,
                })
        except Exception:
            pass
        return detections

    @property
    def detection_count(self) -> int:
        return self._detection_count

    def train(self, data_yaml: str, epochs: int = 100, imgsz: int = 640, batch: int = 16, **kwargs):
        if not self._initialized:
            self.initialize()
        logger.info(f"Starting training on {data_yaml}, epochs={epochs}, imgsz={imgsz}, batch={batch}")
        results = self.model.train(
            data=data_yaml,
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            **kwargs
        )
        return results

    def val(self, data_yaml: str, **kwargs):
        if not self._initialized:
            self.initialize()
        results = self.model.val(data=data_yaml, **kwargs)
        return results

    def export(self, format: str = "onnx", **kwargs):
        if not self._initialized:
            self.initialize()
        return self.model.export(format=format, **kwargs)


class WeaponClassifier:
    CLASSES = ["handgun", "rifle", "knife", "no_weapon"]

    def __init__(self):
        self._initialized = False
        self._model = None

    def initialize(self):
        if self._initialized:
            return
        try:
            import torch
            import torchvision.models as models
            self._model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
            self._model.eval()
            self._initialized = True
        except Exception as e:
            logger.warning(f"Classifier init failed: {e}, using heuristic fallback")
            self._initialized = True

    def classify(self, crop: np.ndarray) -> Dict[str, Any]:
        self.initialize()
        return self._heuristic_classify(crop)

    def _heuristic_classify(self, crop: np.ndarray) -> Dict[str, Any]:
        if crop.size == 0:
            return {"class": "no_weapon", "confidence": 1.0}
        h, w = crop.shape[:2]
        aspect = w / max(h, 1)
        if aspect > 1.3:
            return {"class": "rifle", "confidence": 0.75}
        elif aspect < 0.7:
            return {"class": "knife", "confidence": 0.65}
        elif 0.7 <= aspect <= 1.3:
            return {"class": "handgun", "confidence": 0.70}
        return {"class": "no_weapon", "confidence": 0.85}


def draw_detections(frame: np.ndarray, detections: List[Dict[str, Any]], track_ids: Dict[int, int] = None) -> np.ndarray:
    annotated = frame.copy()
    track_ids = track_ids or {}
    for i, det in enumerate(detections):
        x1, y1, x2, y2 = map(int, det["bbox"])
        cls_name = det["class"]
        conf = det["confidence"]
        track_id = track_ids.get(i, "?")
        color = CLASS_COLORS.get(cls_name, (255, 176, 0))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        label = f"{cls_name.upper()} #{track_id} {conf:.0%}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(annotated, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
        cv2.putText(annotated, label, (x1 + 2, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return annotated
