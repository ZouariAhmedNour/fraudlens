"""Chargement des transactions dans l'entrepôt PostgreSQL."""

from datetime import date

import pandas as pd
import psycopg
from psycopg import sql

COLUMNS = [
    "trans_num",
    "trans_date",
    "trans_date_trans_time",
    "unix_time",
    "cc_num",
    "merchant",
    "category",
    "amt",
    "first",
    "last",
    "gender",
    "street",
    "city",
    "state",
    "zip",
    "lat",
    "long",
    "city_pop",
    "job",
    "dob",
    "merch_lat",
    "merch_long",
    "is_fraud",
]

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS raw.transactions (
    trans_num             text             NOT NULL,
    trans_date            date             NOT NULL,
    trans_date_trans_time timestamp        NOT NULL,
    unix_time             bigint           NOT NULL,
    cc_num                bigint           NOT NULL,
    merchant              text             NOT NULL,
    category              text             NOT NULL,
    amt                   numeric(12, 2)   NOT NULL,
    first                 text,
    last                  text,
    gender                char(1),
    street                text,
    city                  text,
    state                 char(2),
    zip                   integer,
    lat                   double precision,
    long                  double precision,
    city_pop              integer,
    job                   text,
    dob                   date,
    merch_lat             double precision,
    merch_long            double precision,
    is_fraud              smallint         NOT NULL,
    loaded_at             timestamptz      NOT NULL DEFAULT now(),
    PRIMARY KEY (trans_num, trans_date)
) PARTITION BY RANGE (trans_date)
"""

CREATE_INDEX = "CREATE INDEX IF NOT EXISTS transactions_cc_num_idx ON raw.transactions (cc_num)"


def partition_bounds(day: date) -> tuple[date, date]:
    """Premier jour du mois, et premier jour du mois suivant."""
    start = day.replace(day=1)
    end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
    return start, end


def partition_name(day: date) -> str:
    return f"transactions_{day:%Y_%m}"


def ensure_partition(conn: psycopg.Connection, day: date) -> None:
    start, end = partition_bounds(day)
    query = sql.SQL(
        "CREATE TABLE IF NOT EXISTS raw.{} PARTITION OF raw.transactions "
        "FOR VALUES FROM ({}) TO ({})"
    ).format(sql.Identifier(partition_name(day)), sql.Literal(start), sql.Literal(end))
    conn.execute(query)


def load_day(conn: psycopg.Connection, day: date, df: pd.DataFrame) -> int:
    """Remplace les transactions d'une journée. Idempotent."""
    rows = [tuple(record[column] for column in COLUMNS) for record in df.to_dict("records")]
    copy_query = sql.SQL("COPY raw.transactions ({}) FROM STDIN").format(
        sql.SQL(", ").join(sql.Identifier(column) for column in COLUMNS)
    )

    with conn.transaction():
        conn.execute(CREATE_TABLE)
        conn.execute(CREATE_INDEX)
        ensure_partition(conn, day)
        conn.execute("DELETE FROM raw.transactions WHERE trans_date = %s", (day,))
        with conn.cursor() as cursor, cursor.copy(copy_query) as copy:
            for row in rows:
                copy.write_row(row)

    return len(rows)
