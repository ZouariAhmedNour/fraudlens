"""Consumer Kafka : valide les transactions et les écrit dans l'entrepôt."""

import logging
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from fraudlens.contracts import CATEGORIES

logger = logging.getLogger(__name__)


class TransactionEvent(BaseModel):
    """Une transaction reçue de Kafka : mêmes règles que le contrat batch."""

    model_config = ConfigDict(extra="forbid")

    trans_num: str
    trans_date_trans_time: datetime
    unix_time: int
    cc_num: int
    merchant: str
    category: str
    amt: float = Field(gt=0)
    first: str
    last: str
    gender: Literal["F", "M"]
    street: str
    city: str
    state: str = Field(min_length=2, max_length=2)
    zip: int
    lat: float = Field(ge=-90, le=90)
    long: float = Field(ge=-180, le=180)
    city_pop: int = Field(ge=0)
    job: str
    dob: date
    merch_lat: float = Field(ge=-90, le=90)
    merch_long: float = Field(ge=-180, le=180)
    is_fraud: Literal[0, 1]

    @field_validator("category")
    @classmethod
    def known_category(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError(f"catégorie inconnue : {value}")
        return value


@dataclass
class BatchStats:
    valid: int = 0
    invalid: int = 0
    inserted: int = 0

    def add(self, other: "BatchStats") -> None:
        self.valid += other.valid
        self.invalid += other.invalid
        self.inserted += other.inserted


def parse_message(value: bytes | None) -> TransactionEvent:
    return TransactionEvent.model_validate_json(value or b"")


def events_to_frame(events: list[TransactionEvent]) -> pd.DataFrame:
    df = pd.DataFrame([event.model_dump() for event in events])
    df["trans_date"] = df.trans_date_trans_time.dt.date
    return df


def process_batch(
    messages: Iterable, sink: Callable[[pd.DataFrame], int], dlq_producer, dlq_topic: str
) -> BatchStats:
    """Valide un lot : les bons vont dans l'entrepôt, les mauvais dans la DLQ."""
    stats = BatchStats()
    events = []
    for message in messages:
        try:
            events.append(parse_message(message.value()))
        except ValidationError as error:
            reason = str(error)[:500].encode("utf-8")
            dlq_producer.produce(
                dlq_topic, key=message.key(), value=message.value(), headers=[("error", reason)]
            )
            stats.invalid += 1
    dlq_producer.flush()
    stats.valid = len(events)
    if events:
        stats.inserted = sink(events_to_frame(events))
    return stats


def run(
    consumer,
    sink: Callable[[pd.DataFrame], int],
    dlq_producer,
    topic: str,
    dlq_topic: str,
    batch_size: int = 500,
    poll_timeout: float = 1.0,
    max_idle_seconds: float | None = None,
) -> BatchStats:
    """Boucle principale : lire un lot, le traiter, puis commiter l'offset."""
    total = BatchStats()
    idle_since = time.monotonic()
    consumer.subscribe([topic])
    try:
        while True:
            messages = consumer.consume(num_messages=batch_size, timeout=poll_timeout)
            messages = [message for message in messages if _is_ok(message)]
            if not messages:
                idle = time.monotonic() - idle_since
                if max_idle_seconds is not None and idle > max_idle_seconds:
                    break
                continue
            idle_since = time.monotonic()
            stats = process_batch(messages, sink, dlq_producer, dlq_topic)
            consumer.commit(asynchronous=False)
            total.add(stats)
            logger.info(
                "batch valid=%d invalid=%d inserted=%d", stats.valid, stats.invalid, stats.inserted
            )
    finally:
        consumer.close()
    logger.info(
        "consumer stopped valid=%d invalid=%d inserted=%d",
        total.valid,
        total.invalid,
        total.inserted,
    )
    return total


def _is_ok(message) -> bool:
    if message.error():
        logger.warning("kafka error %s", message.error())
        return False
    return True
