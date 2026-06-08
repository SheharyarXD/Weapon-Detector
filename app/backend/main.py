from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import logging
import os

from backend.database import init_database
from backend.api.routes import router
from backend.api.websocket import handle_video_stream, handle_alert_stream

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=== SentinelAI v4.0.1 Starting ===")
    await init_database()
    logger.info("Database initialized")
    yield
    logger.info("=== SentinelAI Shutting Down ===")


app = FastAPI(
    title="SentinelAI API",
    description="Intelligent Weapon Detection & Threat Assessment System",
    version="4.0.1",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.websocket("/ws/video")
async def websocket_video(websocket: WebSocket):
    await handle_video_stream(websocket)

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    await handle_alert_stream(websocket)

if os.path.exists(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

@app.get("/")
async def root():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"status": "SentinelAI API Running", "version": "4.0.1"}

@app.get("/{path:path}")
async def catch_all(path: str):
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"detail": "Frontend not built. Run npm run build."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)
