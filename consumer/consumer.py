"""KafkaConsumerThread — wraps confluent-kafka in a daemon thread."""
from __future__ import annotations

import logging
import threading
from typing import Callable

from confluent_kafka import Consumer, KafkaError, KafkaException, Message

logger = logging.getLogger(__name__)


class KafkaConsumerThread(threading.Thread):
    """Long-running thread that polls Kafka and dispatches messages."""

    def __init__(
        self,
        kafka_config: dict,
        topic: str,
        on_message: Callable[[Message], None],
    ) -> None:
        super().__init__(name="kafka-consumer", daemon=True)
        self._config = kafka_config
        self._topic = topic
        self._on_message = on_message
        self._stop_event = threading.Event()
        self._consumer: Consumer | None = None

    def run(self) -> None:
        self._consumer = Consumer(self._config)
        try:
            self._consumer.subscribe([self._topic])
            logger.info("Kafka consumer subscribed to topic '%s'", self._topic)
            while not self._stop_event.is_set():
                msg: Message | None = self._consumer.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    err = msg.error()
                    if err.code() == KafkaError._PARTITION_EOF:
                        # End of partition — not an error
                        continue
                    logger.error("Kafka error: %s", err)
                    if err.fatal():
                        raise KafkaException(err)
                    continue
                try:
                    self._on_message(msg)
                except Exception:
                    logger.exception("Error processing message offset=%s", msg.offset())
        finally:
            if self._consumer:
                self._consumer.close()
            logger.info("Kafka consumer closed")

    def stop(self) -> None:
        """Signal the poll loop to exit and wait for the thread to finish."""
        self._stop_event.set()
        self.join(timeout=10)
