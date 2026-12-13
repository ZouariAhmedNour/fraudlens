"""Interface en ligne de commande du pipeline FraudLens."""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

import psycopg
import typer
from confluent_kafka import Producer

from fraudlens import ingestion
from fraudlens import producer as kafka_producer
from fraudlens.config import Settings
from fraudlens.contracts import load_transactions
from fraudlens.storage import s3_client

app = typer.Typer(help="Commandes du pipeline de données FraudLens.", no_args_is_help=True)


@app.callback()
def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@app.command()
def land(
    source: Annotated[Path, typer.Option(exists=True, help="CSV Sparkov à déposer")],
) -> None:
    """Valide un CSV et le dépose dans SeaweedFS, un fichier par jour."""
    settings = Settings.from_env()
    ingestion.land(source, s3_client(settings), settings.raw_bucket)


@app.command()
def ingest(
    day: Annotated[datetime, typer.Option("--date", formats=["%Y-%m-%d"], help="Jour à charger")],
) -> None:
    """Charge une journée de SeaweedFS vers PostgreSQL (idempotent)."""
    settings = Settings.from_env()
    with psycopg.connect(settings.pg_conninfo, autocommit=True) as conn:
        ingestion.ingest(day.date(), s3_client(settings), settings.raw_bucket, conn)


@app.command()
def replay(
    source: Annotated[Path, typer.Option(exists=True, help="CSV Sparkov à rejouer")],
    rate: Annotated[float, typer.Option(help="Messages par seconde (0 = sans pause)")] = 50,
    limit: Annotated[int | None, typer.Option(help="Nombre maximum de messages")] = None,
    topic: Annotated[str, typer.Option(help="Topic Kafka de destination")] = "transactions",
) -> None:
    """Rejoue des transactions dans Kafka, triées par date."""
    bootstrap = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
    producer = Producer({"bootstrap.servers": bootstrap, "acks": "all", "enable.idempotence": True})
    records = kafka_producer.records_from_frame(load_transactions(str(source)))
    kafka_producer.replay(producer, topic, records, rate=rate, limit=limit)
