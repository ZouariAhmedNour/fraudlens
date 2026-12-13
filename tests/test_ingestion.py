from datetime import date

import pandas as pd

from fraudlens.contracts import TransactionSchema
from fraudlens.ingestion import prepare_for_load, split_by_day


def test_split_by_day_groups_transactions(valid_df):
    df = TransactionSchema.validate(valid_df)
    df.loc[1, "trans_date_trans_time"] = pd.Timestamp("2019-01-02 10:00:00")

    parts = split_by_day(df)

    assert set(parts) == {date(2019, 1, 1), date(2019, 1, 2)}
    assert all(len(part) == 1 for part in parts.values())


def test_prepare_for_load_adds_partition_column(valid_df):
    df = prepare_for_load(TransactionSchema.validate(valid_df))

    assert df.trans_date.iloc[0] == date(2019, 1, 1)
    assert df.dob.iloc[0] == date(1988, 3, 9)
