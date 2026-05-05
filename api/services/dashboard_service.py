"""Dashboard aggregation queries."""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_trade_counts(db: AsyncSession) -> dict:
    rows = (await db.execute(
        text("SELECT status, COUNT(*) FROM trades GROUP BY status")
    )).fetchall()
    counts = {
        "PARSE_ERROR": 0,
        "VALIDATION_FAILED": 0,
        "PENDING_BOOKING": 0,
        "BOOKED": 0,
        "REJECTED": 0,
        "DUPLICATE": 0,
    }
    for status, count in rows:
        if status in counts:
            counts[status] = count
    return counts


async def get_recent_activity(db: AsyncSession, limit: int = 10) -> list[dict]:
    rows = (await db.execute(
        text(
            "SELECT id, occ_symbol, status, updated_at "
            "FROM trades ORDER BY updated_at DESC LIMIT :lim"
        ),
        {"lim": limit},
    )).fetchall()
    return [
        {
            "id": str(row[0]),
            "occ_symbol": row[1],
            "status": row[2],
            "updated_at": row[3].isoformat() if row[3] else None,
        }
        for row in rows
    ]
