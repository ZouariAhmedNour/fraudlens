import json

import numpy as np
import pandas as pd

from fraudlens.contracts import TransactionSchema
from fraudlens.producer import message_key, records_from_frame, replay, serialize


class FakeProducer:
    """Faux producer : enregistre les messages au lieu de les envoyer."""

    def __init__(self):
        self.messages = []
        self.flushed = False

    def produce(self, topic, key, value, on_delivery):
        self.messages.append((topic, key, value))

    def poll(self, timeout):
        return 0

    def flush(self):
        self.flushed = True


def test_serialize_converts_dates_and_numpy_numbers():
    record = {"when": pd.Timestamp("2020-06-21 12:14:25"), "cc_num": np.int64(42)}

    payload = json.loads(serialize(record))

    assert payload == {"when": "2020-06-21T12:14:25", "cc_num": 42}


def test_message_key_is_the_card_number():
    assert message_key({"cc_num": 2703186189652095}) == b"2703186189652095"


def test_records_are_sorted_by_time(valid_df):
    df = TransactionSchema.validate(valid_df).iloc[::-1]

    records = list(records_from_frame(df))

    assert records[0]["trans_num"] == "a1"
    assert records[1]["trans_num"] == "b2"


def test_replay_sends_every_record_with_its_card_key(valid_df):
    producer = FakeProducer()
    records = records_from_frame(TransactionSchema.validate(valid_df))

    sent = replay(producer, "transactions", records)

    assert sent == 2
    assert [key for _, key, _ in producer.messages] == [b"2703186189652095", b"630423337322"]
    assert all(topic == "transactions" for topic, _, _ in producer.messages)
    assert producer.flushed


def test_replay_respects_the_limit(valid_df):
    producer = FakeProducer()
    records = records_from_frame(TransactionSchema.validate(valid_df))

    sent = replay(producer, "transactions", records, limit=1)

    assert sent == 1
    assert len(producer.messages) == 1
