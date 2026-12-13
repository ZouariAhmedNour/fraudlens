"""Configuration lue dans les variables d'environnement."""

import os
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True)
class Settings:
    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    raw_bucket: str
    pg_host: str
    pg_port: int
    pg_database: str
    pg_user: str
    pg_password: str

    @classmethod
    def from_env(cls) -> Self:
        return cls(
            s3_endpoint=os.getenv("S3_ENDPOINT", "http://localhost:8333"),
            s3_access_key=os.environ["S3_ACCESS_KEY"],
            s3_secret_key=os.environ["S3_SECRET_KEY"],
            raw_bucket=os.getenv("RAW_BUCKET", "raw"),
            pg_host=os.getenv("PG_HOST", "localhost"),
            pg_port=int(os.getenv("POSTGRES_PORT", "5433")),
            pg_database=os.getenv("POSTGRES_DB", "fraudlens"),
            pg_user="ingestion",
            pg_password=os.environ["INGESTION_PG_PASSWORD"],
        )

    @property
    def pg_conninfo(self) -> str:
        return (
            f"host={self.pg_host} port={self.pg_port} dbname={self.pg_database} "
            f"user={self.pg_user} password={self.pg_password}"
        )
