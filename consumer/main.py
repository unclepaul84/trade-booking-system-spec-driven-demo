"""Consumer service entrypoint.

Starts the KafkaConsumerThread and writes a heartbeat event every 5 seconds
so the API's /api/kafka-status endpoint can report connectivity state.
"""
from __future__ import annotations

import logging
import os
import signal
import sys
import threading
import uuid
from datetime import datetime, timezone

from confluent_kafka import Message
from sqlalchemy.exc import IntegrityError

from consumer import KafkaConsumerThread
from database import get_session
from models.event import Event
from models.raw_message import RawMessage
from models.trade import Trade
from parser import ParseError, parse_fixml
from validation import validate_trade
from auto_action import maybe_auto_action_sync

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

KAFKA_BOOTSTRAP_SERVERS = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
KAFKA_TOPIC = os.environ["KAFKA_TOPIC"]
KAFKA_CONSUMER_GROUP = os.environ["KAFKA_CONSUMER_GROUP"]
KAFKA_AUTO_OFFSET_RESET = os.environ.get("KAFKA_AUTO_OFFSET_RESET", "earliest")

KAFKA_CONFIG = {
    "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
    "group.id": KAFKA_CONSUMER_GROUP,
    "auto.offset.reset": KAFKA_AUTO_OFFSET_RESET,
    "enable.auto.commit": False,
}

HEARTBEAT_INTERVAL = 5  # seconds


def process_message(msg: Message) -> None:
    """Process a single Kafka message end-to-end."""
    raw_xml_bytes: bytes = msg.value() or b""
    raw_xml: str = raw_xml_bytes.decode("utf-8", errors="replace")

    with get_session() as session:
        # 1. Store raw message verbatim
        raw_msg = RawMessage(
            received_at=datetime.now(timezone.utc),
            kafka_topic=msg.topic(),
            kafka_partition=msg.partition(),
            kafka_offset=msg.offset(),
            raw_xml=raw_xml,
            parse_status="ok",
        )
        session.add(raw_msg)
        session.flush()  # get raw_msg.id

        try:
            # 2. Parse FIXML
            trade_fields = parse_fixml(raw_xml)
        except ParseError as exc:
            raw_msg.parse_status = "parse_error"
            raw_msg.parse_error_detail = str(exc)
            # Create a PARSE_ERROR trade so it appears in the dashboard and blotter
            parse_error_trade = Trade(
                raw_message_id=raw_msg.id,
                source="kafka",
                status="PARSE_ERROR",
                validation_errors=[str(exc)],
            )
            session.add(parse_error_trade)
            session.commit()
            logger.warning("Parse error (offset=%s): %s", msg.offset(), exc)
            return

        # 3. Check for duplicate RptID
        report_id = trade_fields.get("report_id")
        existing_trade = None
        if report_id:
            existing_trade = (
                session.query(Trade)
                .filter(Trade.report_id == report_id, Trade.status != "DUPLICATE")
                .first()
            )

        if existing_trade is not None:
            # Create a DUPLICATE record
            dup_trade = Trade(
                raw_message_id=raw_msg.id,
                source="kafka",
                status="DUPLICATE",
                report_id=report_id,
                duplicate_of_id=existing_trade.id,
                occ_symbol=trade_fields.get("occ_symbol"),
                side=trade_fields.get("side"),
                contra_side=trade_fields.get("contra_side"),
                contra_account_ref=trade_fields.get("contra_account_ref"),
                quantity=trade_fields.get("quantity"),
                price=trade_fields.get("price"),
                trade_date=trade_fields.get("trade_date"),
                account_ref=trade_fields.get("account_ref"),
                exchange_mic=trade_fields.get("exchange_mic"),
                exec_id=trade_fields.get("exec_id"),
                cl_ord_id=trade_fields.get("cl_ord_id"),
            )
            session.add(dup_trade)
            session.commit()
            logger.info("Duplicate RptID '%s' — trade stored as DUPLICATE", report_id)
            return

        # 4. Validate trade fields
        errors = validate_trade(trade_fields, session)
        status = "PENDING_BOOKING" if not errors else "VALIDATION_FAILED"

        # 5. Resolve FKs
        option_series_id = None
        account_db_id = None
        contra_account_db_id = None
        if trade_fields.get("occ_symbol"):
            from sqlalchemy import text
            row = session.execute(
                text("SELECT id FROM option_series WHERE occ_symbol = :s LIMIT 1"),
                {"s": trade_fields["occ_symbol"]},
            ).fetchone()
            if row:
                option_series_id = row[0]
        if trade_fields.get("account_ref"):
            from sqlalchemy import text
            row = session.execute(
                text("SELECT id FROM accounts WHERE account_id = :a LIMIT 1"),
                {"a": trade_fields["account_ref"]},
            ).fetchone()
            if row:
                account_db_id = row[0]
        if trade_fields.get("contra_account_ref"):
            from sqlalchemy import text
            row = session.execute(
                text("SELECT id FROM accounts WHERE account_id = :a LIMIT 1"),
                {"a": trade_fields["contra_account_ref"]},
            ).fetchone()
            if row:
                contra_account_db_id = row[0]

        trade = Trade(
            raw_message_id=raw_msg.id,
            source="kafka",
            status=status,
            report_id=report_id,
            exec_id=trade_fields.get("exec_id"),
            cl_ord_id=trade_fields.get("cl_ord_id"),
            occ_symbol=trade_fields.get("occ_symbol"),
            option_series_id=option_series_id,
            side=trade_fields.get("side"),
            contra_side=trade_fields.get("contra_side"),
            contra_account_ref=trade_fields.get("contra_account_ref"),
            contra_account_id=contra_account_db_id,
            quantity=trade_fields.get("quantity"),
            price=trade_fields.get("price"),
            trade_date=trade_fields.get("trade_date"),
            account_ref=trade_fields.get("account_ref"),
            account_id=account_db_id,
            exchange_mic=trade_fields.get("exchange_mic"),
            validation_errors=errors if errors else None,
        )
        session.add(trade)
        session.commit()
        session.refresh(trade)  # reload expired attributes before auto-action
        logger.info(
            "Trade stored: report_id=%s status=%s offset=%s",
            report_id,
            status,
            msg.offset(),
        )

        # 6. Trigger auto-action evaluation for PENDING_BOOKING trades
        if status == "PENDING_BOOKING":
            try:
                maybe_auto_action_sync(trade, session)
            except Exception:
                logger.exception("Auto-action sync failed for trade %s", trade.id)


def _heartbeat_loop(stop_event: threading.Event) -> None:
    """Write a consumer_heartbeat Event every HEARTBEAT_INTERVAL seconds."""
    while not stop_event.wait(timeout=HEARTBEAT_INTERVAL):
        try:
            with get_session() as session:
                ev = Event(
                    event_type="consumer_heartbeat",
                    entity_id=uuid.uuid4(),
                    payload={"status": "connected"},
                    created_at=datetime.now(timezone.utc),
                )
                session.add(ev)
                session.commit()
        except Exception:
            logger.exception("Failed to write heartbeat event")


def main() -> None:
    stop_event = threading.Event()
    consumer_thread = KafkaConsumerThread(KAFKA_CONFIG, KAFKA_TOPIC, process_message)

    heartbeat_thread = threading.Thread(
        target=_heartbeat_loop, args=(stop_event,), name="heartbeat", daemon=True
    )

    def _shutdown(signum, frame):  # noqa: ARG001
        logger.info("Shutdown signal received — stopping consumer")
        stop_event.set()
        consumer_thread.stop()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    logger.info(
        "Starting consumer: broker=%s topic=%s group=%s",
        KAFKA_BOOTSTRAP_SERVERS,
        KAFKA_TOPIC,
        KAFKA_CONSUMER_GROUP,
    )
    consumer_thread.start()
    heartbeat_thread.start()

    # Block main thread until stopped
    consumer_thread.join()


if __name__ == "__main__":
    main()
