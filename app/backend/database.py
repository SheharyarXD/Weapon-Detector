import aiosqlite
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from backend.config import DB_PATH


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_database():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                weapon_type TEXT NOT NULL,
                threat_level TEXT NOT NULL,
                threat_score INTEGER NOT NULL,
                person_id INTEGER,
                camera_id TEXT,
                confidence REAL,
                bbox_x1 REAL,
                bbox_y1 REAL,
                bbox_x2 REAL,
                bbox_y2 REAL,
                frame_path TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS detection_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                incident_id INTEGER,
                weapon_type TEXT,
                confidence REAL,
                threat_score INTEGER,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS system_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                event_type TEXT,
                message TEXT,
                severity TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                date TEXT PRIMARY KEY,
                total_detections INTEGER DEFAULT 0,
                avg_threat_score REAL DEFAULT 0,
                critical_alerts INTEGER DEFAULT 0,
                high_alerts INTEGER DEFAULT 0,
                medium_alerts INTEGER DEFAULT 0,
                low_alerts INTEGER DEFAULT 0,
                most_detected_weapon TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS training_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                model_name TEXT,
                epochs INTEGER,
                batch_size INTEGER,
                img_size INTEGER,
                dataset_path TEXT,
                best_map REAL,
                final_map REAL,
                status TEXT,
                weights_path TEXT
            )
        """)
        await db.commit()


async def log_incident(
    weapon_type: str,
    threat_level: str,
    threat_score: int,
    person_id: Optional[int] = None,
    camera_id: str = "CAM-001",
    confidence: float = 0.0,
    bbox: Optional[List[float]] = None,
    frame_path: Optional[str] = None
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        bbox_vals = bbox or [0, 0, 0, 0]
        cursor = await db.execute(
            """INSERT INTO incidents
               (weapon_type, threat_level, threat_score, person_id, camera_id,
                confidence, bbox_x1, bbox_y1, bbox_x2, bbox_y2, frame_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (weapon_type, threat_level, threat_score, person_id, camera_id,
             confidence, *bbox_vals, frame_path)
        )
        incident_id = cursor.lastrowid
        await db.execute(
            """INSERT INTO detection_logs
               (incident_id, weapon_type, confidence, threat_score)
               VALUES (?, ?, ?, ?)""",
            (incident_id, weapon_type, confidence, threat_score)
        )
        await db.commit()
        return incident_id


async def log_system_event(event_type: str, message: str, severity: str = "info"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO system_events (event_type, message, severity) VALUES (?, ?, ?)",
            (event_type, message, severity)
        )
        await db.commit()


async def get_incidents(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM incidents ORDER BY timestamp DESC LIMIT ? OFFSET ?",
            (limit, offset)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def get_incident_by_id(incident_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM incidents WHERE id = ?", (incident_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def delete_incident(incident_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
        await db.commit()
        return cursor.rowcount > 0


async def get_dashboard_stats() -> Dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT COUNT(*) as count FROM incidents") as c:
            total = (await c.fetchone())["count"]
        today = datetime.now().strftime("%Y-%m-%d")
        async with db.execute(
            "SELECT COUNT(*) as count FROM incidents WHERE DATE(timestamp) = ?",
            (today,)
        ) as c:
            today_count = (await c.fetchone())["count"]
        async with db.execute(
            "SELECT threat_level, COUNT(*) as count FROM incidents GROUP BY threat_level"
        ) as c:
            by_level = {row["threat_level"]: row["count"] async for row in c}
        async with db.execute(
            "SELECT weapon_type, COUNT(*) as count FROM incidents GROUP BY weapon_type"
        ) as c:
            by_weapon = {row["weapon_type"]: row["count"] async for row in c}
        async with db.execute(
            "SELECT AVG(threat_score) as avg FROM incidents"
        ) as c:
            avg_score = (await c.fetchone())["avg"] or 0
        return {
            "total_incidents": total,
            "today_incidents": today_count,
            "by_threat_level": by_level,
            "by_weapon_type": by_weapon,
            "avg_threat_score": round(avg_score, 1),
            "critical_today": by_level.get("CRITICAL", 0),
        }


async def get_detection_timeline(hours: int = 24) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        start_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        async with db.execute(
            """SELECT strftime('%H', timestamp) as hour,
                      threat_level, COUNT(*) as count
               FROM incidents WHERE timestamp > ?
               GROUP BY hour, threat_level ORDER BY hour""",
            (start_time,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def get_weapon_frequency() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT weapon_type, COUNT(*) as count,
                      ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM incidents), 1) as pct
               FROM incidents GROUP BY weapon_type ORDER BY count DESC"""
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def get_system_events(limit: int = 50) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM system_events ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def export_incidents_csv() -> str:
    import csv
    import io
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM incidents ORDER BY timestamp DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "ID", "Timestamp", "Weapon Type", "Threat Level", "Threat Score",
                "Person ID", "Camera ID", "Confidence"
            ])
            for row in rows:
                writer.writerow([
                    row["id"], row["timestamp"], row["weapon_type"],
                    row["threat_level"], row["threat_score"],
                    row["person_id"], row["camera_id"], row["confidence"]
                ])
            return output.getvalue()


async def log_training_run(
    model_name: str,
    epochs: int,
    batch_size: int,
    img_size: int,
    dataset_path: str,
    status: str = "running",
    best_map: Optional[float] = None,
    final_map: Optional[float] = None,
    weights_path: Optional[str] = None
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO training_runs
               (model_name, epochs, batch_size, img_size, dataset_path, status, best_map, final_map, weights_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (model_name, epochs, batch_size, img_size, dataset_path, status, best_map, final_map, weights_path)
        )
        await db.commit()
        return cursor.lastrowid


async def update_training_run(run_id: int, **kwargs):
    async with aiosqlite.connect(DB_PATH) as db:
        fields = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [run_id]
        await db.execute(
            f"UPDATE training_runs SET {fields} WHERE id = ?",
            values
        )
        await db.commit()


async def get_training_runs(limit: int = 20) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM training_runs ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
