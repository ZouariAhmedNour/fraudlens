from datetime import date

import boto3
import pandas as pd
import pytest
from moto import mock_aws

from fraudlens.contracts import TransactionSchema
from fraudlens.storage import day_key, read_parquet, upload_parquet


@pytest.fixture
def s3(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket="raw")
        yield client


def test_day_key_uses_hive_format():
    assert day_key(date(2019, 3, 14)) == "transactions/dt=2019-03-14/transactions.parquet"


def test_parquet_round_trip(s3, valid_df):
    df = TransactionSchema.validate(valid_df)

    upload_parquet(s3, "raw", "test.parquet", df)
    back = read_parquet(s3, "raw", "test.parquet")

    pd.testing.assert_frame_equal(back, df, check_dtype=False)
