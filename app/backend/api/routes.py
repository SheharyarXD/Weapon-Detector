from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, File, Form
from typing import Optional, List
from datetime import datetime
import json
import os

from backend.database import (
    get_dashboard_stats, get_incidents, get_incident_by_id,
    delete_incident, export_incidents_csv, log_system_event,
    get_detection_timeline, get_weapon_frequency, get_system_events,
    log_training_run, update_training_run, get_training_runs
)
from backend.config import MODELS_DIR, DATASETS_DIR

router = APIRouter(prefix="/api")


@router.get("/health")
async def health_check():
    return {
        "status": "operational",
        "version": "4.0.1",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/stats/dashboard")
async def dashboard_stats():
    stats = await get_dashboard_stats()
    return stats


@router.get("/incidents")
async def list_incidents(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    threat_level: Optional[str] = None,
    weapon_type: Optional[str] = None,
):
    incidents = await get_incidents(limit, offset)
    if threat_level:
        incidents = [i for i in incidents if i["threat_level"] == threat_level.upper()]
    if weapon_type:
        incidents = [i for i in incidents if i["weapon_type"] == weapon_type.lower()]
    return {"incidents": incidents, "total": len(incidents)}


@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: int):
    incident = await get_incident_by_id(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.delete("/incidents/{incident_id}")
async def remove_incident(incident_id: int):
    success = await delete_incident(incident_id)
    if not success:
        raise HTTPException(status_code=404, detail="Incident not found")
    await log_system_event("incident", f"Deleted incident #{incident_id}", "info")
    return {"success": True, "message": "Incident deleted"}


@router.get("/incidents/export/csv")
async def export_csv():
    csv_data = await export_incidents_csv()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sentinel_incidents.csv"}
    )


@router.get("/analytics/timeline")
async def analytics_timeline(hours: int = Query(24, ge=1, le=168)):
    data = await get_detection_timeline(hours)
    return {"timeline": data}


@router.get("/analytics/weapon-freq")
async def analytics_weapon_freq():
    data = await get_weapon_frequency()
    return {"frequencies": data}


@router.get("/analytics/daily-stats")
async def analytics_daily():
    stats = await get_dashboard_stats()
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "total_detections": stats["total_incidents"],
        "avg_threat_score": stats["avg_threat_score"],
        "critical_alerts": stats["critical_today"],
        "by_weapon": stats["by_weapon_type"],
    }


@router.get("/models/status")
async def model_status():
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    custom_model_exists = os.path.exists(os.path.join(MODELS_DIR, "weapon_detector.pt"))
    return {
        "detector": {"status": "loaded", "model": "yolov8n", "device": device, "custom_trained": custom_model_exists},
        "classifier": {"status": "loaded", "model": "efficientnet_b0", "device": device},
        "tracker": {"status": "active", "algorithm": "bytetrack"},
        "version": "4.0.1",
    }


@router.get("/events")
async def system_events(limit: int = Query(50, ge=1, le=500)):
    events = await get_system_events(limit)
    return {"events": events}


@router.post("/training/start")
async def start_training(
    data_yaml: str = Form(...),
    epochs: int = Form(100),
    batch_size: int = Form(16),
    img_size: int = Form(640),
    model_name: str = Form("yolov8n"),
):
    run_id = await log_training_run(
        model_name=model_name,
        epochs=epochs,
        batch_size=batch_size,
        img_size=img_size,
        dataset_path=data_yaml,
        status="queued"
    )
    await log_system_event("training", f"Training run #{run_id} queued: {model_name} on {data_yaml}", "info")
    return {"run_id": run_id, "status": "queued"}


@router.get("/training/runs")
async def list_training_runs(limit: int = Query(20, ge=1, le=100)):
    runs = await get_training_runs(limit)
    return {"runs": runs}


@router.post("/datasets/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_name: str = Form(...)
):
    dataset_path = DATASETS_DIR / dataset_name
    dataset_path.mkdir(parents=True, exist_ok=True)
    file_path = dataset_path / file.filename
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    await log_system_event("dataset", f"Uploaded dataset: {dataset_name}/{file.filename}", "info")
    return {"success": True, "dataset_name": dataset_name, "file": file.filename}


@router.get("/datasets/list")
async def list_datasets():
    datasets = []
    if DATASETS_DIR.exists():
        for d in DATASETS_DIR.iterdir():
            if d.is_dir():
                image_count = len(list(d.glob("**/*.jpg"))) + len(list(d.glob("**/*.png")))
                label_count = len(list(d.glob("**/*.txt")))
                datasets.append({
                    "name": d.name,
                    "path": str(d),
                    "images": image_count,
                    "labels": label_count,
                })
    return {"datasets": datasets}
