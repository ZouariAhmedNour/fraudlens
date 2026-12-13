from datetime import date

import psycopg
import pytest
from testcontainers.postgres import PostgresContainer

from fraudlens.contracts import TransactionSchema
from fraudlens.ingestion import prepare_for_load
from fraudlens.warehouse import load_day, partition_bounds, partition_name

DAY = date(2019, 1, 1)


def test_partition_bounds_in_the_middle_of_the_year():
    assert partition_bounds(date(2019, 3, 14)) == (date(2019, 3, 1), date(2019, 4, 1))


def test_partition_bounds_in_december():
    assert partition_bounds(date(2019, 12, 31)) == (date(2019, 12, 1), date(2020, 1, 1))


def test_partition_name():
    assert partition_name(date(2019, 3, 14)) == "transactions_2019_03"


@pytest.fixture(scope="module")
def pg_conn():
    with PostgresContainer("postgres:16", driver=None) as container:
        with psycopg.connect(container.get_connection_url(), autocommit=True) as conn:
            conn.execute("CREATE SCHEMA raw")
            yield conn


def count_day(conn, day):
    query = "SELECT count(*) FROM raw.transactions WHERE trans_date = %s"
    return conn.execute(query, (day,)).fetchone()[0]


def test_load_day_is_idempotent(pg_conn, valid_df):
    df = prepare_for_load(TransactionSchema.validate(valid_df))

    load_day(pg_conn, DAY, df)
    load_day(pg_conn, DAY, df)

    assert count_day(pg_conn, DAY) == 2


def test_reload_replaces_the_day(pg_conn, valid_df):
    df = prepare_for_load(TransactionSchema.validate(valid_df))

    load_day(pg_conn, DAY, df)
    load_day(pg_conn, DAY, df.iloc[:1])

    assert count_day(pg_conn, DAY) == 1
