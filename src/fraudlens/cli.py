"""Interface en ligne de commande du pipeline FraudLens."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Annotated

import psycopg
import typer

from fraudlens import ingestion
from fraudlens.config import Settings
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
