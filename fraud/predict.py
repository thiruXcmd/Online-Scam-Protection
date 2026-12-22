"""
E1-S6: The predict function. One payment in, a risk score from 0 to 1 out.

How it works:
  1. The caller gives the new payment, the user's earlier payments and the user's home city.
  2. We put them in a small table and run the SAME build_features() used in training, so the app
     and the model can never calculate a feature in two different ways.
  3. We keep the last row (the new payment) and ask the saved XGBoost model for its score.

A payment is a plain dictionary:
  needed   : amount, receiver_id, device_id, time (datetime or text like "2026-12-22T14:30:00")
  optional : type ("TRANSFER" by default, or "CASH_OUT" / "PAYMENT"), travel_mode (True/False),
             city, country, lat, lon      (device location; missing if the user did not opt in)
             ip_lat, ip_lon               (rough location of the IP address)

!! The score ranks risk. It is NOT the real chance of fraud: class weights push scores up.
!! Isolation Forest is not mixed in, because E1-S5 showed blending lowers PR-AUC.

Run a demo from the project root (needs fraud/models/xgb_fraud.pkl from E1-S4):
    venv\\Scripts\\python -m fraud.predict
"""

import time as timer
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from fraud.features import build_features
from fraud.location_sim import CITY_NAMES
from fraud.train_model import MODEL_PATH

# The model counts time in whole hours ("step"). We count hours from a fixed Monday midnight.
EPOCH = datetime(2025, 1, 6)
IST = timezone(timedelta(hours=5, minutes=30))  # times with a time zone are turned into Indian time

LOCATION_COLUMNS = ["device_lat", "device_lon", "ip_lat", "ip_lon"]


@lru_cache(maxsize=None)
def load_model(path=MODEL_PATH):
    """Read the model from disk once, then reuse it (loading is the slow part)."""
    return joblib.load(path)


def to_time(value):
    """Accept a datetime or ISO text and return a plain Indian-time datetime."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is not None:
        value = value.astimezone(IST).replace(tzinfo=None)
    return value


def to_step(value):
    """Whole hours since EPOCH, like the 'step' column in PaySim."""
    return int((to_time(value) - EPOCH).total_seconds() // 3600)


def to_row(payment, home_city):
    """Turn one payment dictionary into a row with the column names build_features() expects."""
    return {
        "user_id": 0,  # the table only ever holds one user
        "step": to_step(payment["time"]),
        "amount": float(payment["amount"]),
        "type": payment.get("type", "TRANSFER"),
        "receiver_id": payment["receiver_id"],
        "device_id": payment["device_id"],
        "home_city": home_city,
        "city": payment.get("city"),
        "country": payment.get("country"),
        "device_lat": payment.get("lat"),
        "device_lon": payment.get("lon"),
        "ip_lat": payment.get("ip_lat"),
        "ip_lon": payment.get("ip_lon"),
        "travel_mode": bool(payment.get("travel_mode", False)),
        "isFraud": 0,  # unknown for a new payment; build_features only copies it through
    }


def features_for(payment, history, home_city):
    """Return the one-row feature table for `payment`, using only the user's EARLIER payments."""
    if home_city not in CITY_NAMES:
        raise ValueError(f"home_city must be one of {CITY_NAMES}")
    if float(payment["amount"]) <= 0:
        raise ValueError("amount must be more than 0")

    now = to_time(payment["time"])
    earlier = sorted((p for p in history if to_time(p["time"]) <= now), key=lambda p: to_time(p["time"]))

    table = pd.DataFrame([to_row(p, home_city) for p in earlier + [payment]])
    table["home_city"] = pd.Categorical(table["home_city"], categories=CITY_NAMES)
    table[LOCATION_COLUMNS] = table[LOCATION_COLUMNS].astype(float)  # missing location becomes NaN

    row = build_features(table).iloc[[-1]].copy()  # the new payment is the last row

    # No location (not opted in) means "nothing suspicious", not an error.
    row[["dist_from_home_km", "device_ip_gap_km"]] = row[["dist_from_home_km", "device_ip_gap_km"]].fillna(0.0)
    # If no earlier payment had a location, we cannot say a city or country is new.
    if not any(p.get("city") for p in earlier):
        row[["new_city", "new_country"]] = 0
    return row


def predict(payment, history, home_city, model_path=MODEL_PATH):
    """Return the risk score (0 = looks safe, 1 = looks like fraud) for one payment."""
    saved = load_model(model_path)
    row = features_for(payment, history, home_city)
    return float(np.clip(saved["model"].predict_proba(row[saved["features"]])[0, 1], 0.0, 1.0))


if __name__ == "__main__":
    # A made-up Chennai user: 30 daily payments to 3 known receivers from one phone.
    chennai = {"city": "Chennai", "country": "India", "lat": 13.08, "lon": 80.27,
               "ip_lat": 13.08, "ip_lon": 80.27, "device_id": "my-phone"}
    now = datetime(2026, 12, 22, 14, 0)
    history = [{**chennai, "time": now - timedelta(days=d), "amount": 40000 + 1000 * (d % 5),
                "receiver_id": f"friend-{d % 3}"} for d in range(30, 0, -1)]

    normal = {**chennai, "time": now, "amount": 42000, "receiver_id": "friend-1"}
    attacker = {**normal, "amount": 900000, "receiver_id": "stranger", "device_id": "unknown-phone"}
    far_away = {**attacker, "city": "London", "country": "UK", "lat": 51.51, "lon": -0.13,
                "ip_lat": 51.51, "ip_lon": -0.13}
    just_paid = history + [{**normal, "time": now - timedelta(hours=1)}]  # in Chennai an hour ago

    cases = [
        ("Usual payment", normal, history),
        ("New receiver only", {**normal, "receiver_id": "stranger"}, history),
        ("New device + new receiver + big amount", attacker, history),
        ("Same, from London 1 hour after Chennai", far_away, just_paid),
        ("First ever payment, no location", {"time": now, "amount": 500, "receiver_id": "shop",
                                             "device_id": "my-phone"}, []),
    ]

    print("NOTE: the model was trained with SIMULATED location, receiver and device data.")
    load_model()
    for name, payment, past in cases:
        start = timer.perf_counter()
        score = predict(payment, past, "Chennai")
        print(f"{name:<42} score {score:.4f}   ({(timer.perf_counter() - start) * 1000:.0f} ms)")
