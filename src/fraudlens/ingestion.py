"""Étapes du pipeline batch : déposer, puis charger."""

import logging
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

from fraudlens.contracts import TransactionSchema, load_transactions
from fraudlens.storage import day_key, read_parquet, upload_parquet
from fraudlens.warehouse import load_day

logger = logging.getLogger(__name__)


def split_by_day(df: pd.DataFrame) -> dict[date, pd.DataFrame]:
    days = df.trans_date_trans_time.dt.date
    return {day: group.reset_index(drop=True) for day, group in df.groupby(days)}


def prepare_for_load(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne de partition et convertit les dates."""
    out = df.copy()
    out["trans_date"] = out.trans_date_trans_time.dt.date
    out["dob"] = out.dob.dt.date
    return out


def land(source: Path, client, bucket: str) -> int:
    """Valide un CSV et le dépose dans le stockage, un fichier Parquet par jour."""
    df = load_transactions(str(source))
    parts = split_by_day(df)
    for day, part in parts.items():
        upload_parquet(client, bucket, day_key(day), part)
    logger.info("landed source=%s days=%d rows=%d", source.name, len(parts), len(df))
    return len(parts)


def ingest(day: date, client, bucket: str, conn: psycopg.Connection) -> int:
    """Charge une journée du stockage vers l'entrepôt."""
    df = read_parquet(client, bucket, day_key(day))
    df = TransactionSchema.validate(df, lazy=True)
    rows = load_day(conn, day, prepare_for_load(df))
    logger.info("ingested date=%s rows=%d", day, rows)
    return rows
