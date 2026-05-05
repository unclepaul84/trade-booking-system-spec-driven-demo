"""Simulate router — publish raw FIXML to Kafka for testing."""
from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "trade-inbound")

router = APIRouter(prefix="/api/simulate", tags=["simulate"])


class SimulateRequest(BaseModel):
    xml: str


@router.post("/fixml", status_code=202)
async def simulate_fixml(body: SimulateRequest):
    """Publish a raw FIXML message to Kafka, simulating an inbound trade capture report."""
    if not body.xml or not body.xml.strip():
        raise HTTPException(status_code=422, detail="xml field must not be empty")

    try:
        from confluent_kafka import Producer, KafkaException

        producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})
        msg_id = uuid.uuid4().hex[:8].upper()
        producer.produce(KAFKA_TOPIC, value=body.xml.encode("utf-8"))
        producer.flush(timeout=5)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to publish to Kafka: {exc}") from exc

    return {"status": "accepted", "message_id": msg_id, "topic": KAFKA_TOPIC}
