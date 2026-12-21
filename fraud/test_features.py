"""Tests for fraud/features.py on a tiny hand-made table where we know the right answers.
Run:  venv\\Scripts\\python -m pytest fraud
"""

import numpy as np
import pandas as pd

from fraud.features import build_features
from fraud.location_sim import CITIES, CITY_NAMES, CITY_COUNTRY


def row(step, amount, receiver, device, city, ip_city=None, mode=0, fraud=0, typ="TRANSFER"):
    """One payment by user 1 whose home city is Chennai."""
    c = CITY_NAMES.index(city)
    ic = CITY_NAMES.index(ip_city or city)
    return {"step": step, "type": typ, "amount": amount, "user_id": 1, "receiver_id": receiver,
            "device_id": device, "home_city": "Chennai", "city": city, "country": CITY_COUNTRY[c],
            "device_lat": CITIES[c][2], "device_lon": CITIES[c][3],
            "ip_lat": CITIES[ic][2], "ip_lon": CITIES[ic][3],
            "travel_mode": mode, "isFraud": fraud}


def make_table():
    rows = [
        row(10, 100, receiver=5, device=1, city="Chennai"),
        row(11, 100, receiver=5, device=1, city="Chennai"),
        row(12, 100, receiver=6, device=1, city="Chennai"),                      # new receiver
        # 1 hour later, in London, from a new device:
        row(13, 1000, receiver=99, device=77, city="London", fraud=1),
        row(14, 100, receiver=5, device=1, city="Chennai", ip_city="London"),    # device vs IP gap
    ]
    df = pd.DataFrame(rows)
    df["home_city"] = pd.Categorical(df["home_city"], categories=CITY_NAMES)
    df["city"] = pd.Categorical(df["city"], categories=CITY_NAMES)
    return df


def test_features_on_known_example():
    df = make_table()
    f = build_features(df)

    assert list(f["new_receiver"]) == [1, 0, 1, 1, 0]          # first time paying 5, 6, 99
    assert list(f["receiver_pay_count"]) == [0, 1, 0, 0, 2]
    assert list(f["new_device"]) == [0, 0, 0, 1, 0]            # first payment is the baseline
    assert list(f["new_city"]) == [0, 0, 0, 1, 0]              # London is new at step 13
    assert list(f["new_country"]) == [0, 0, 0, 1, 0]
    assert f["amount_vs_avg"].iloc[3] == 10.0                  # 1000 vs earlier average of 100
    assert f["txn_count_6h"].iloc[3] == 3                      # steps 10, 11, 12 are within 6 hours
    assert f["impossible_travel"].iloc[3] == 1                 # Chennai -> London in 1 hour
    assert f["impossible_travel"].iloc[1] == 0
    assert f["dist_from_home_km"].iloc[3] > 8000
    assert f["device_ip_gap_km"].iloc[4] > 8000                # device in Chennai, IP in London
    assert f["device_ip_gap_km"].iloc[0] < 1


def test_original_row_order_is_kept():
    df = make_table().sample(frac=1, random_state=0)           # shuffle the rows
    f = build_features(df)
    # Row labelled fraud must still be the same row after features are built.
    assert list(f["isFraud"]) == list(df["isFraud"])
    assert list(f.index) == list(range(len(df)))
