import json

import pandas as pd
import pytest
from pydantic import ValidationError

from fraudlens.consumer import BatchStats, parse_message, process_batch
from fraudlens.contracts import TransactionSchema
from fraudlens.producer import records_from_frame, serialize


class FakeMessage:
    def __init__(self, value, key=b"key"):
        self._value = value
        self._key = key

    def value(self):
        return self._value

    def key(self):
        return self._key

    def error(self):
        return None


class FakeProducer:
    def __init__(self):
        self.messages = []

    def produce(self, topic, key, value, headers=None, on_delivery=None):
        self.messages.append({"topic": topic, "value": value, "headers": headers})

    def flush(self):
        pass


@pytest.fixture
def valid_payloads(valid_df) -> list[bytes]:
    return [serialize(r) for r in records_from_frame(TransactionSchema.validate(valid_df))]


def test_parse_valid_message(valid_payloads):
    event = parse_message(valid_payloads[0])

    assert event.trans_num == "a1"
    assert event.amt == 4.97


def test_parse_rejects_negative_amount(valid_payloads):
    record = json.loads(valid_payloads[0])
    record["amt"] = -5

    with pytest.raises(ValidationError):
        parse_message(json.dumps(record).encode())


def test_parse_rejects_garbage():
    with pytest.raises(ValidationError):
        parse_message(b"hello")


def test_process_batch_routes_invalid_messages_to_dlq(valid_payloads):
    messages = [FakeMessage(valid_payloads[0]), FakeMessage(valid_payloads[1]), FakeMessage(b"x")]
    received = []

    def sink(df: pd.DataFrame) -> int:
        received.append(df)
        return len(df)

    dlq = FakeProducer()

    stats = process_batch(messages, sink, dlq, "transactions.dlq")

    assert stats == BatchStats(valid=2, invalid=1, inserted=2)
    assert len(received[0]) == 2
    assert dlq.messages[0]["value"] == b"x"
    assert dlq.messages[0]["headers"][0][0] == "error"
