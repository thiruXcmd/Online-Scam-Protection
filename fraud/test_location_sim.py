"""Tests for fraud/location_sim.py on a small fake table.
Run:  venv\\Scripts\\python -m pytest fraud
"""

import numpy as np
import pandas as pd

from fraud.location_sim import haversine_km, simulate_location, MIN_IMPOSSIBLE_KM


def fake_transactions(n=20000, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        "step": rng.integers(1, 200, n),
        "isFraud": (rng.random(n) < 0.03).astype(int),
    })


def test_haversine_known_distance():
    # Chennai to Mumbai is roughly 1030 km.
    d = haversine_km(13.08, 80.27, 19.08, 72.88)
    assert 1000 < d < 1060


def test_columns_added_and_repeatable():
    df = fake_transactions()
    a = simulate_location(df, n_users=200)
    b = simulate_location(df, n_users=200)
    for col in ["user_id", "home_city", "city", "country", "device_lat", "device_lon",
                "ip_lat", "ip_lon", "travel_mode", "injected_impossible_travel"]:
        assert col in a.columns
    assert a.equals(b)  # same seed -> same result


def test_injected_rows_are_really_impossible():
    df = simulate_location(fake_transactions(), n_users=200)
    injected = df[df["injected_impossible_travel"]]
    assert len(injected) > 0
    assert injected["isFraud"].eq(1).all()  # only fraud rows are injected

    genuine = df[df["isFraud"] == 0]
    for _, row in injected.head(50).iterrows():
        # The same user paid genuinely 1-2 steps earlier ...
        earlier = genuine[(genuine["user_id"] == row["user_id"])
                          & (genuine["step"] >= row["step"] - 2)
                          & (genuine["step"] < row["step"])]
        assert len(earlier) > 0
        # ... and the fraud payment's IP location is 1500+ km from that earlier payment.
        km = haversine_km(earlier["device_lat"], earlier["device_lon"], row["ip_lat"], row["ip_lon"])
        assert km.max() >= MIN_IMPOSSIBLE_KM - 50  # small allowance for the random jitter


def test_genuine_rows_are_not_injected():
    df = simulate_location(fake_transactions(), n_users=200)
    assert not df.loc[df["isFraud"] == 0, "injected_impossible_travel"].any()
