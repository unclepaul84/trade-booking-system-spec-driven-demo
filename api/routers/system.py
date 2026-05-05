"""System endpoints — health, kafka config, kafka status, dashboard."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.dashboard_service import get_recent_activity, get_trade_counts

router = APIRouter(prefix="/api", tags=["system"])

KAFKA_CONNECTED_THRESHOLD = timedelta(seconds=10)
KAFKA_RECONNECTING_THRESHOLD = timedelta(seconds=15)


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "db": "ok" if db_ok else "error",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/config/kafka")
async def kafka_config():
    return {
        "bootstrap_servers": os.environ.get("KAFKA_BOOTSTRAP_SERVERS", ""),
        "topic": os.environ.get("KAFKA_TOPIC", ""),
        "consumer_group": os.environ.get("KAFKA_CONSUMER_GROUP", ""),
        "auto_offset_reset": os.environ.get("KAFKA_AUTO_OFFSET_RESET", ""),
    }


async def _kafka_connectivity(db: AsyncSession) -> tuple[str, float | None]:
    """Return (status, seconds_since_last_heartbeat) where status is 'connected', 'reconnecting', or 'disconnected'."""
    row = (await db.execute(
        text(
            "SELECT created_at FROM events WHERE event_type = 'consumer_heartbeat' "
            "ORDER BY created_at DESC LIMIT 1"
        )
    )).fetchone()
    if row is None:
        return "disconnected", None
    age: timedelta = datetime.now(timezone.utc) - row[0].replace(tzinfo=timezone.utc)
    seconds = age.total_seconds()
    if age <= KAFKA_CONNECTED_THRESHOLD:
        return "connected", seconds
    if age <= KAFKA_RECONNECTING_THRESHOLD:
        return "reconnecting", seconds
    return "disconnected", seconds


@router.get("/kafka-status")
async def kafka_status(db: AsyncSession = Depends(get_db)):
    status, seconds = await _kafka_connectivity(db)
    return {"status": status, "seconds_since_heartbeat": seconds}


@router.get("/dashboard")
async def dashboard(db: AsyncSession = Depends(get_db)):
    counts = await get_trade_counts(db)
    kafka, _ = await _kafka_connectivity(db)
    activity = await get_recent_activity(db)
    return {
        "trade_counts": counts,
        "kafka_status": kafka,
        "recent_activity": activity,
    }
