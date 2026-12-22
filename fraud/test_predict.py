"""Tests for fraud/predict.py. They train a tiny throw-away model, so no dataset is needed.
Run:  venv\\Scripts\\python -m pytest fraud
"""

import time
from datetime import datetime, timedelta

import pytest

from fraud.predict import EPOCH, features_for, predict
from fraud.test_train_model import make_feats
from fraud.train_model import make_xgboost, save_model
from fraud.features import FEATURE_COLUMNS

NOW = datetime(2026, 12, 22, 14, 0)
CHENNAI = {"city": "Chennai", "country": "India", "lat": 13.08, "lon": 80.27,
           "ip_lat": 13.08, "ip_lon": 80.27, "device_id": "phone", "receiver_id": "friend", "amount": 100}
HISTORY = [{**CHENNAI, "time": NOW - timedelta(hours=1)}]


@pytest.fixture
def model_path(tmp_path):
    feats = make_feats()
    model = make_xgboost(feats["isFraud"])
    model.fit(feats[FEATURE_COLUMNS], feats["isFraud"])
    path = tmp_path / "m.pkl"
    save_model(model, 0.5, path)
    return path


def test_score_is_between_0_and_1_and_fast(model_path):
    start = time.perf_counter()
    score = predict({**CHENNAI, "time": NOW}, HISTORY, "Chennai", model_path)
    assert 0.0 <= score <= 1.0
    assert time.perf_counter() - start < 2


def test_features_see_the_history():
    london = {**CHENNAI, "time": NOW, "amount": 500, "receiver_id": "stranger", "device_id": "other",
              "city": "London", "country": "UK", "lat": 51.51, "lon": -0.13}
    row = features_for(london, HISTORY, "Chennai").iloc[0]
    assert row["new_receiver"] == 1 and row["new_device"] == 1
    assert row["new_city"] == 1 and row["new_country"] == 1
    assert row["impossible_travel"] == 1
    assert row["amount_vs_avg"] == 5.0
    assert row["device_ip_gap_km"] > 5000
    assert row["txn_count_6h"] == 1


def test_future_payments_are_ignored():
    future = [{**CHENNAI, "time": NOW + timedelta(days=1)}]
    row = features_for({**CHENNAI, "time": NOW}, future, "Chennai").iloc[0]
    assert row["new_receiver"] == 1 and row["receiver_pay_count"] == 0


def test_missing_location_is_neutral():
    payment = {"time": NOW, "amount": 100, "receiver_id": "friend", "device_id": "phone"}
    row = features_for(payment, HISTORY, "Chennai").iloc[0]
    for column in ["dist_from_home_km", "travel_speed_kmh", "impossible_travel",
                   "device_ip_gap_km", "new_city", "new_country"]:
        assert row[column] == 0


def test_time_text_with_time_zone_becomes_indian_time():
    row = features_for({**CHENNAI, "time": "2026-12-22T08:30:00Z"}, [], "Chennai").iloc[0]
    assert row["hour_of_day"] == 14
    assert row["day_of_week"] == (NOW - EPOCH).days % 7


def test_bad_input_is_rejected():
    with pytest.raises(ValueError):
        features_for({**CHENNAI, "time": NOW, "amount": 0}, [], "Chennai")
    with pytest.raises(ValueError):
        features_for({**CHENNAI, "time": NOW}, [], "Atlantis")


def test_a_few_km_makes_no_difference():
    # Same city, slightly different spot: must give the same features as not moving at all.
    nearby = {**CHENNAI, "time": NOW, "lat": 13.10, "lon": 80.25, "ip_lat": 13.20}
    exact = {**CHENNAI, "time": NOW}
    assert features_for(nearby, HISTORY, "Chennai").equals(features_for(exact, HISTORY, "Chennai"))
