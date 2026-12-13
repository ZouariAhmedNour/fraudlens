import psycopg
import pytest
from confluent_kafka import Consumer, Producer
from testcontainers.community.kafka import KafkaContainer
from testcontainers.community.postgres import PostgresContainer

from fraudlens.consumer import run
from fraudlens.contracts import TransactionSchema
from fraudlens.producer import records_from_frame, replay
from fraudlens.warehouse import upsert_transactions


@pytest.fixture(scope="module")
def kafka_bootstrap():
    with KafkaContainer() as kafka:
        yield kafka.get_bootstrap_server()


@pytest.fixture(scope="module")
def pg_conn():
    with PostgresContainer("postgres:16", driver=None) as container:
        with psycopg.connect(container.get_connection_url(), autocommit=True) as conn:
            conn.execute("CREATE SCHEMA raw")
            yield conn


def consume_all(bootstrap, conn):
    consumer = Consumer(
        {
            "bootstrap.servers": bootstrap,
            "group.id": "test",
            "enable.auto.commit": False,
            "auto.offset.reset": "earliest",
        }
    )
    dlq = Producer({"bootstrap.servers": bootstrap})
    return run(
        consumer,
        sink=lambda df: upsert_transactions(conn, df),
        dlq_producer=dlq,
        topic="transactions",
        dlq_topic="transactions.dlq",
        max_idle_seconds=10,
    )


def count_rows(conn):
    return conn.execute("SELECT count(*) FROM raw.transactions").fetchone()[0]


def test_stream_end_to_end(kafka_bootstrap, pg_conn, valid_df):
    producer = Producer({"bootstrap.servers": kafka_bootstrap})
    records = list(records_from_frame(TransactionSchema.validate(valid_df)))
    replay(producer, "transactions", records)
    producer.produce("transactions", key=b"bad", value=b"not json")
    producer.flush()

    stats = consume_all(kafka_bootstrap, pg_conn)

    assert stats.valid == 2
    assert stats.invalid == 1
    assert count_rows(pg_conn) == 2

    # Redélivrance : les mêmes transactions arrivent une seconde fois
    replay(producer, "transactions", records)
    stats = consume_all(kafka_bootstrap, pg_conn)

    assert stats.valid == 2
    assert stats.inserted == 0
    assert count_rows(pg_conn) == 2
