from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set
import asyncio
import json
import logging
from datetime import datetime

from backend.pipeline.video_processor import VideoProcessor
from backend.database import log_system_event
from backend.config import YOLO_CUSTOM_MODEL
logger = logging.getLogger(__name__)

active_streams: Dict[str, WebSocket] = {}
active_processors: Dict[str, VideoProcessor] = {}


async def handle_video_stream(websocket: WebSocket):
    await websocket.accept()
    client_id = f"{websocket.client.host}:{websocket.client.port}"
    processor = None
    try:
        config_data = await websocket.receive_text()
        config = json.loads(config_data)
        source = config.get("source", r"c:\Users\XD GAMING\Downloads\video1.mp4")
        camera_id = config.get("camera_id", "CAM-001")
        model_path = config.get("model_path", YOLO_CUSTOM_MODEL)
        logger.info(f"Video stream started: client={client_id}, camera={camera_id}, source={source}")
        await log_system_event("stream", f"Stream started: {camera_id}", "info")
        processor = VideoProcessor(camera_id=camera_id, source=source, model_path=model_path)
        active_processors[client_id] = processor
        active_streams[client_id] = websocket

        async def on_alert(detection):
            alert_msg = {
                "type": "alert",
                "timestamp": detection.get("timestamp", ""),
                "threat_level": detection.get("threat_level", "LOW"),
                "message": f"{detection.get('class', 'unknown').upper()} detected - Person #{detection.get('id', '?')}",
                "person_id": detection.get("id"),
                "confidence": detection.get("confidence", 0),
            }
            try:
                await websocket.send_json(alert_msg)
            except Exception:
                pass

        processor.set_callbacks(alert_cb=on_alert)

        async for frame_data in processor.stream_generator():
            try:
                await websocket.send_json({
                    "type": "frame",
                    "timestamp": frame_data["timestamp"],
                    "image": frame_data["image"],
                    "detections": frame_data["detections"],
                    "camera_id": frame_data["camera_id"],
                    "frame_num": frame_data["frame_num"],
                })
            except Exception as e:
                logger.warning(f"Send error to {client_id}: {e}")
                break

    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if processor:
            processor.stop()
        active_processors.pop(client_id, None)
        active_streams.pop(client_id, None)
        await log_system_event("stream", f"Stream ended: {client_id}", "info")


async def handle_alert_stream(websocket: WebSocket):
    await websocket.accept()
    client_id = f"alert_{websocket.client.host}:{websocket.client.port}"
    active_streams[client_id] = websocket
    try:
        while True:
            await asyncio.sleep(1)
            await websocket.send_json({
                "type": "heartbeat",
                "timestamp": datetime.utcnow().isoformat(),
            })
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        active_streams.pop(client_id, None)


async def broadcast_alert(alert: dict):
    disconnected = []
    for client_id, ws in active_streams.items():
        if client_id.startswith("alert_"):
            try:
                await ws.send_json(alert)
            except Exception:
                disconnected.append(client_id)
    for cid in disconnected:
        active_streams.pop(cid, None)
