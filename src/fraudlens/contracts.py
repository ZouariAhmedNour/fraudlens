"""Contrat de données des transactions Sparkov."""

import sys

import pandas as pd
import pandera.pandas as pa
from pandera.typing import Series

CATEGORIES = [
    "entertainment",
    "food_dining",
    "gas_transport",
    "grocery_net",
    "grocery_pos",
    "health_fitness",
    "home",
    "kids_pets",
    "misc_net",
    "misc_pos",
    "personal_care",
    "shopping_net",
    "shopping_pos",
    "travel",
]


class TransactionSchema(pa.DataFrameModel):
    """Une ligne = une transaction par carte."""

    trans_num: Series[str] = pa.Field(unique=True)
    trans_date_trans_time: Series[pd.Timestamp]
    unix_time: Series[int]
    cc_num: Series[int]
    merchant: Series[str]
    category: Series[str] = pa.Field(isin=CATEGORIES)
    amt: Series[float] = pa.Field(gt=0)
    first: Series[str]
    last: Series[str]
    gender: Series[str] = pa.Field(isin=["F", "M"])
    street: Series[str]
    city: Series[str]
    state: Series[str] = pa.Field(str_length={"min_value": 2, "max_value": 2})
    zip: Series[int]
    lat: Series[float] = pa.Field(ge=-90, le=90)
    long: Series[float] = pa.Field(ge=-180, le=180)
    city_pop: Series[int] = pa.Field(ge=0)
    job: Series[str]
    dob: Series[pd.Timestamp]
    merch_lat: Series[float] = pa.Field(ge=-90, le=90)
    merch_long: Series[float] = pa.Field(ge=-180, le=180)
    is_fraud: Series[int] = pa.Field(isin=[0, 1])

    @pa.dataframe_check
    def born_before_transaction(cls, df: pd.DataFrame) -> Series[bool]:
        """Un client ne peut pas payer avant sa naissance."""
        return df["dob"] < df["trans_date_trans_time"]

    class Config:
        coerce = True
        strict = True


def load_transactions(path: str) -> pd.DataFrame:
    """Lit un CSV Sparkov et le valide contre le contrat."""
    df = pd.read_csv(path, index_col=0)
    return TransactionSchema.validate(df, lazy=True)


if __name__ == "__main__":
    data = load_transactions(sys.argv[1])
    print(f"{len(data):,} transactions valides")
    print(f"Période : {data.trans_date_trans_time.min()} → {data.trans_date_trans_time.max()}")
    print(f"Taux de fraude : {data.is_fraud.mean():.2%}")
