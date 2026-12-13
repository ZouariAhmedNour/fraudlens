"""Lecture et écriture de fichiers Parquet dans le stockage S3."""

from datetime import date
from io import BytesIO

import boto3
import pandas as pd
from botocore.config import Config

from fraudlens.config import Settings


def s3_client(settings: Settings):
    """Client S3 configuré pour SeaweedFS."""
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name="us-east-1",
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def day_key(day: date) -> str:
    """Chemin du fichier d'une journée, au format Hive."""
    return f"transactions/dt={day.isoformat()}/transactions.parquet"


def upload_parquet(client, bucket: str, key: str, df: pd.DataFrame) -> None:
    buffer = BytesIO()
    df.to_parquet(buffer, index=False)
    client.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())


def read_parquet(client, bucket: str, key: str) -> pd.DataFrame:
    response = client.get_object(Bucket=bucket, Key=key)
    return pd.read_parquet(BytesIO(response["Body"].read()))
