"""Rejoue des transactions dans Kafka, comme une plateforme de paiement."""

import json
import logging
import time
from collections.abc import Iterable, Iterator
from datetime import date, datetime

import pandas as pd

logger = logging.getLogger(__name__)


def _json_default(value):
    """Convertit en JSON ce que json.dumps ne sait pas traiter seul."""
    if isinstance(value, datetime | date):
        return value.isoformat()
    if hasattr(value, "item"):  # nombres numpy (int64…)
        return value.item()
    raise TypeError(f"Type non sérialisable : {type(value)}")


def serialize(record: dict) -> bytes:
    return json.dumps(record, default=_json_default, ensure_ascii=False).encode("utf-8")


def message_key(record: dict) -> bytes:
    """La clé est le numéro de carte : toutes ses transactions vont dans la même partition."""
    return str(record["cc_num"]).encode("utf-8")


def records_from_frame(df: pd.DataFrame) -> Iterator[dict]:
    """Transactions triées par date, une par une."""
    ordered = df.sort_values("trans_date_trans_time")
    for row in ordered.itertuples(index=False):
        yield row._asdict()


def replay(
    producer, topic: str, records: Iterable[dict], rate: float = 0, limit: int | None = None
) -> int:
    """Envoie les transactions dans Kafka. rate = messages par seconde (0 = sans pause)."""
    sent = 0
    errors = []

    def on_delivery(error, message):
        if error is not None:
            errors.append(error)

    for record in records:
        if limit is not None and sent >= limit:
            break
        producer.produce(
            topic, key=message_key(record), value=serialize(record), on_delivery=on_delivery
        )
        producer.poll(0)
        sent += 1
        if sent % 1000 == 0:
            logger.info("replayed messages=%d", sent)
        if rate > 0:
            time.sleep(1 / rate)

    producer.flush()
    if errors:
        raise RuntimeError(f"{len(errors)} messages non livrés, premier : {errors[0]}")
    logger.info("replay finished topic=%s messages=%d", topic, sent)
    return sent
