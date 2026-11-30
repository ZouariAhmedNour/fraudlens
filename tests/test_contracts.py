import pandas as pd
import pandera.pandas as pa
import pytest

from fraudlens.contracts import TransactionSchema


@pytest.fixture
def valid_df() -> pd.DataFrame:
    """Deux transactions valides, écrites à la main."""
    return pd.DataFrame(
        {
            "trans_num": ["a1", "b2"],
            "trans_date_trans_time": ["2019-01-01 00:00:18", "2019-01-01 00:01:02"],
            "unix_time": [1325376018, 1325376062],
            "cc_num": [2703186189652095, 630423337322],
            "merchant": ["fraud_Rippin", "fraud_Heller"],
            "category": ["misc_net", "grocery_pos"],
            "amt": [4.97, 107.23],
            "first": ["Jennifer", "Stephanie"],
            "last": ["Banks", "Gill"],
            "gender": ["F", "F"],
            "street": ["561 Perry Cove", "43039 Riley Greens"],
            "city": ["Moravian Falls", "Orient"],
            "state": ["NC", "WA"],
            "zip": [28654, 99160],
            "lat": [36.0788, 48.8878],
            "long": [-81.1781, -118.2105],
            "city_pop": [3495, 149],
            "job": ["Psychologist", "Teacher"],
            "dob": ["1988-03-09", "1978-06-21"],
            "merch_lat": [36.011293, 49.159047],
            "merch_long": [-82.048315, -118.186462],
            "is_fraud": [0, 0],
        }
    )


def test_valid_data_passes(valid_df):
    TransactionSchema.validate(valid_df, lazy=True)


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [
        ("amt", -5.0),
        ("category", "crypto"),
        ("is_fraud", 2),
        ("gender", "X"),
        ("lat", 120.0),
        ("state", "NCA"),
    ],
)
def test_invalid_value_is_rejected(valid_df, column, bad_value):
    valid_df.loc[0, column] = bad_value
    with pytest.raises(pa.errors.SchemaErrors):
        TransactionSchema.validate(valid_df, lazy=True)


def test_duplicate_transaction_is_rejected(valid_df):
    valid_df.loc[1, "trans_num"] = "a1"
    with pytest.raises(pa.errors.SchemaErrors):
        TransactionSchema.validate(valid_df, lazy=True)


def test_birth_after_transaction_is_rejected(valid_df):
    valid_df.loc[0, "dob"] = "2030-01-01"
    with pytest.raises(pa.errors.SchemaErrors):
        TransactionSchema.validate(valid_df, lazy=True)


def test_unexpected_column_is_rejected(valid_df):
    valid_df["surprise"] = 1
    with pytest.raises(pa.errors.SchemaErrors):
        TransactionSchema.validate(valid_df, lazy=True)
