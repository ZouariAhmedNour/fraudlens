import pandas as pd
import pytest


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
