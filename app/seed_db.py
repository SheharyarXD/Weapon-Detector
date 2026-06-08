#!/usr/bin/env python3
"""Seed the SentinelAI database with initial incident data."""
import asyncio
import random
from datetime import datetime, timedelta
from backend.database import init_database, log_incident, log_system_event


async def seed():
    await init_database()
    print("Database initialized")

    weapon_types = ["handgun", "knife", "rifle", "no_weapon"]
    threat_levels = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    cameras = ["CAM-001", "CAM-002", "CAM-003", "CAM-004"]

    # Generate 50 sample incidents
    for i in range(50):
        level = random.choice(threat_levels)
        weapon = random.choice(weapon_types)
        score = {
            "LOW": random.randint(1, 25),
            "MEDIUM": random.randint(26, 50),
            "HIGH": random.randint(51, 75),
            "CRITICAL": random.randint(76, 100),
        }[level]

        timestamp = datetime.now() - timedelta(
            days=random.randint(0, 7),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )

        await log_incident(
            weapon_type=weapon,
            threat_level=level,
            threat_score=score,
            person_id=random.randint(1, 100),
            camera_id=random.choice(cameras),
            confidence=round(random.uniform(0.3, 0.99), 3),
            bbox=[
                random.randint(10, 400),
                random.randint(10, 300),
                random.randint(450, 630),
                random.randint(350, 470),
            ],
        )

    # Log system events
    events = [
        ("system", "SentinelAI v4.0.1 started", "info"),
        ("model", "YOLOv8n detector loaded on CPU", "info"),
        ("model", "EfficientNet-B0 classifier loaded", "info"),
        ("tracker", "BYTETracker initialized", "info"),
        ("stream", "Stream started: CAM-001", "info"),
        ("database", "Database initialized with 50 seed records", "info"),
    ]
    for event_type, message, severity in events:
        await log_system_event(event_type, message, severity)

    print("Database seeded successfully with 50 incidents")


if __name__ == "__main__":
    asyncio.run(seed())
