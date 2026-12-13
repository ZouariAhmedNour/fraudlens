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


def _ensure_structure(conn: psycopg.Connection, days) -> None:
    """Table, index et partitions mensuelles nécessaires pour ces jours."""
    conn.execute(CREATE_TABLE)
    conn.execute(CREATE_INDEX)
    for month_start in {day.replace(day=1) for day in days}:
        ensure_partition(conn, month_start)


def _copy_rows(conn: psycopg.Connection, table: sql.Composable, df: pd.DataFrame) -> None:
    rows = [tuple(record[column] for column in COLUMNS) for record in df.to_dict("records")]
    copy_query = sql.SQL("COPY {} ({}) FROM STDIN").format(
        table, sql.SQL(", ").join(sql.Identifier(column) for column in COLUMNS)
    )
    with conn.cursor() as cursor, cursor.copy(copy_query) as copy:
        for row in rows:
            copy.write_row(row)


def load_day(conn: psycopg.Connection, day: date, df: pd.DataFrame) -> int:
    """Remplace les transactions d'une journée. Idempotent."""
    with conn.transaction():
        _ensure_structure(conn, [day])
        conn.execute("DELETE FROM raw.transactions WHERE trans_date = %s", (day,))
        _copy_rows(conn, sql.SQL("raw.transactions"), df)
    return len(df)


def upsert_transactions(conn: psycopg.Connection, df: pd.DataFrame) -> int:
    """Insère des transactions en ignorant celles déjà présentes. Renvoie le nombre insérées."""
    if df.empty:
        return 0
    with conn.transaction():
        _ensure_structure(conn, set(df.trans_date))
        conn.execute(
            "CREATE TEMP TABLE incoming (LIKE raw.transactions INCLUDING DEFAULTS) ON COMMIT DROP"
        )
        _copy_rows(conn, sql.Identifier("incoming"), df)
        cursor = conn.execute(
            "INSERT INTO raw.transactions SELECT * FROM incoming "
            "ON CONFLICT (trans_num, trans_date) DO NOTHING"
        )
        return cursor.rowcount
