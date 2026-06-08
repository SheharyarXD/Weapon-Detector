import numpy as np
from typing import List, Dict, Any, Tuple
from collections import defaultdict
import logging

try:
    from ultralytics.trackers.byte_tracker import BYTETracker
    BYTETRACK_AVAILABLE = True
except ImportError:
    BYTETRACK_AVAILABLE = False

logger = logging.getLogger(__name__)


class Track:
    _id_counter = 0

    def __init__(self, bbox: List[float], class_name: str, confidence: float):
        Track._id_counter += 1
        self.id = Track._id_counter
        self.bbox = bbox
        self.class_name = class_name
        self.confidence = confidence
        self.age = 0
        self.hits = 1
        self.time_since_update = 0
        self.history = [bbox.copy()]
        self.weapon_class = None
        self.threat_score = 0
        self.max_threat = 0

    def update(self, bbox: List[float], confidence: float):
        self.bbox = bbox
        self.confidence = confidence
        self.hits += 1
        self.time_since_update = 0
        self.history.append(bbox.copy())
        if len(self.history) > 30:
            self.history = self.history[-30:]

    def predict(self):
        self.age += 1
        self.time_since_update += 1

    def is_confirmed(self, min_hits: int = 3) -> bool:
        return self.hits >= min_hits

    def is_deleted(self, max_age: int = 30) -> bool:
        return self.time_since_update > max_age

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.bbox[0] + self.bbox[2]) / 2, (self.bbox[1] + self.bbox[3]) / 2)


class ByteTrackWrapper:
    def __init__(self, track_thresh: float = 0.5, track_buffer: int = 30, match_thresh: float = 0.8, frame_rate: int = 30):
        self.track_thresh = track_thresh
        self.track_buffer = track_buffer
        self.match_thresh = match_thresh
        self.frame_rate = frame_rate
        self._tracker = None
        self.tracks: List[Track] = []
        self._track_map: Dict[int, int] = {}

    def initialize(self):
        if self._tracker is None and BYTETRACK_AVAILABLE:
            try:
                from ultralytics.trackers.byte_tracker import BYTETracker
                self._tracker = BYTETracker(
                    track_thresh=self.track_thresh,
                    track_buffer=self.track_buffer,
                    match_thresh=self.match_thresh,
                    frame_rate=self.frame_rate
                )
                logger.info("BYTETracker initialized")
            except Exception as e:
                logger.warning(f"BYTETracker init failed: {e}, using IOU fallback")
                self._tracker = None

    def update(self, detections: List[Dict[str, Any]], frame_shape: Tuple[int, ...] = None) -> List[Track]:
        self.initialize()
        if self._tracker is not None and frame_shape is not None:
            try:
                return self._update_bytetrack(detections, frame_shape)
            except Exception as e:
                logger.warning(f"BYTETracker update failed: {e}, using IOU fallback")
        return self._update_iou(detections)

    def _update_bytetrack(self, detections: List[Dict[str, Any]], frame_shape: Tuple[int, ...]) -> List[Track]:
        import torch
        if not detections:
            dets = torch.zeros((0, 5))
        else:
            dets_list = []
            for d in detections:
                x1, y1, x2, y2 = d["bbox"]
                conf = d["confidence"]
                dets_list.append([x1, y1, x2, y2, conf])
            dets = torch.tensor(dets_list, dtype=torch.float32)
        img_shape = frame_shape[:2] if len(frame_shape) >= 2 else (480, 640)
        results = type('Results', (), {'boxes': type('Boxes', (), {'xyxy': dets[:, :4] if len(dets) > 0 else torch.zeros((0, 4)), 'conf': dets[:, 4:5] if len(dets) > 0 else torch.zeros((0, 1)), 'cls': torch.zeros((max(len(dets), 1), 1))})(), 'id': None})()
        try:
            tracks = self._tracker.update(dets, img_shape)
        except Exception:
            return self._update_iou(detections)
        output_tracks = []
        self._track_map = {}
        if hasattr(tracks, '__iter__'):
            for i, t in enumerate(tracks):
                track_id = int(t.track_id) if hasattr(t, 'track_id') else i + 1
                bbox = t.tlbr.tolist() if hasattr(t, 'tlbr') else detections[i]["bbox"] if i < len(detections) else [0,0,0,0]
                det = detections[i] if i < len(detections) else {"class": "person", "confidence": 0.5}
                track = Track(bbox, det["class"], det["confidence"])
                track.id = track_id
                track.hits = t.score if hasattr(t, 'score') else 1
                output_tracks.append(track)
                self._track_map[i] = track_id
        self.tracks = output_tracks
        return output_tracks

    def _update_iou(self, detections: List[Dict[str, Any]]) -> List[Track]:
        tracker = IOUTracker()
        return tracker.update(detections)

    def get_active_tracks(self) -> List[Track]:
        return self.tracks

    def get_track_map(self) -> Dict[int, int]:
        return self._track_map

    def reset(self):
        self._tracker = None
        self.tracks = []
        self._track_map = {}
        Track._id_counter = 0


class IOUTracker:
    def __init__(self, iou_threshold: float = 0.3, max_age: int = 30, min_hits: int = 3):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.min_hits = min_hits
        self.tracks: List[Track] = []
        self._unmatched_dets = []

    def compute_iou(self, bbox1: List[float], bbox2: List[float]) -> float:
        x1 = max(bbox1[0], bbox2[0])
        y1 = max(bbox1[1], bbox2[1])
        x2 = min(bbox1[2], bbox2[2])
        y2 = min(bbox1[3], bbox2[3])
        inter_area = max(0, x2 - x1) * max(0, y2 - y1)
        if inter_area == 0:
            return 0.0
        area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
        area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
        union_area = area1 + area2 - inter_area
        return inter_area / union_area if union_area > 0 else 0.0

    def update(self, detections: List[Dict[str, Any]]) -> List[Track]:
        for track in self.tracks:
            track.predict()
        matched_tracks = []
        unmatched_dets = list(range(len(detections)))
        unmatched_tracks = list(range(len(self.tracks)))
        if self.tracks and detections:
            iou_matrix = np.zeros((len(self.tracks), len(detections)))
            for i, track in enumerate(self.tracks):
                for j, det in enumerate(detections):
                    iou_matrix[i, j] = self.compute_iou(track.bbox, det["bbox"])
            matched_track_indices = set()
            matched_det_indices = set()
            indices = np.dstack(np.unravel_index(np.argsort(-iou_matrix.ravel()), iou_matrix.shape))[0]
            for ti, di in indices:
                if ti in matched_track_indices or di in matched_det_indices:
                    continue
                if iou_matrix[ti, di] >= self.iou_threshold:
                    self.tracks[ti].update(detections[di]["bbox"], detections[di]["confidence"])
                    matched_tracks.append(self.tracks[ti])
                    matched_track_indices.add(ti)
                    matched_det_indices.add(di)
                    if di in unmatched_dets:
                        unmatched_dets.remove(di)
                    if ti in unmatched_tracks:
                        unmatched_tracks.remove(ti)
        for di in unmatched_dets:
            det = detections[di]
            new_track = Track(det["bbox"], det["class"], det["confidence"])
            self.tracks.append(new_track)
            matched_tracks.append(new_track)
        self.tracks = [t for t in self.tracks if not t.is_deleted(self.max_age)]
        return [t for t in self.tracks if t.is_confirmed(self.min_hits)]

    def get_active_tracks(self) -> List[Track]:
        return [t for t in self.tracks if t.is_confirmed(self.min_hits)]

    def get_track_map(self) -> Dict[int, int]:
        return {i: t.id for i, t in enumerate(self.tracks) if t.is_confirmed(self.min_hits)}

    def reset(self):
        self.tracks = []
        Track._id_counter = 0
