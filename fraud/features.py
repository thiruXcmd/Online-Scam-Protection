"""
E1-S3: Build the features the fraud model will learn from.

Input : the table from fraud.location_sim.simulate_location (PaySim + simulated users/location).
Output: one row per transaction with the feature columns below, plus the fraud label.

Key idea: every feature uses ONLY what the bank knew BEFORE that payment (the user's earlier
payments). We sort each user's payments by time and look backwards, never forwards. Otherwise the
model would "cheat" by seeing the future.

We deliberately do NOT use PaySim's balance columns (oldbalanceOrg, newbalanceDest, ...).
In PaySim they almost give the answer away, and a real app would not have them in this form.

Run from the project root:
    venv\\Scripts\\python -m fraud.features
"""

import numpy as np
import pandas as pd

from fraud.location_sim import haversine_km, CITY_LAT, CITY_LON

# Speed above this between two payments is treated as impossible (a plane is ~900 km/h).
IMPOSSIBLE_SPEED_KMH = 900

# Distances below this count as 0, "the same place". Location is only rough, and without this the
# model learned from the few km of random noise in the simulation: an exact 0 km (or a user who
# shares no location, which is filled in as 0) made a likely theft look much safer.
SAME_PLACE_KM = 50

FEATURE_COLUMNS = [
    # --- transaction features ---
    "amount_log",            # log of the amount (so huge amounts do not dominate)
    "hour_of_day",           # 0-23, fraud is more common at odd hours
    "day_of_week",           # 0-6
    "is_transfer",           # payment type TRANSFER (fraud only happens in TRANSFER and CASH_OUT)
    "is_cash_out",           # payment type CASH_OUT
    "new_receiver",          # 1 if this user never paid this receiver before
    "receiver_pay_count",    # how many times this user paid this receiver before
    "txn_count_6h",          # user's payments in the last 6 hours (recent burst)
    "amount_vs_avg",         # amount divided by the user's average earlier amount (sudden jump)
    # --- device feature ---
    "new_device",            # 1 if this user never used this device before
    # --- location features (SIMULATED data) ---
    "dist_from_home_km",     # distance of the device from the user's home city
    "travel_speed_kmh",      # distance from previous payment / hours since it
    "impossible_travel",     # 1 if that speed is above IMPOSSIBLE_SPEED_KMH
    "device_ip_gap_km",      # distance between device location and IP address location
    "new_city",              # 1 if the user never paid from this city before
    "new_country",           # 1 if the user never paid from this country before
    "travel_mode",           # 1 if the user switched travel mode ON for this trip
]


def rough_distance(lat1, lon1, lat2, lon2):
    """Distance in km, but 0 when it is below SAME_PLACE_KM. Missing locations stay missing."""
    km = haversine_km(lat1, lon1, lat2, lon2)
    return km * ~(km < SAME_PLACE_KM)


def build_features(df, label="isFraud"):
    """Return the feature table (same row order as df) with FEATURE_COLUMNS and the label."""
    n = len(df)

    # Sort by user, then time, so "earlier payments" are simply the rows above. Original row
    # positions are remembered in `order` so we can restore the order at the end.
    order = np.lexsort((np.arange(n), df["step"].to_numpy(), df["user_id"].to_numpy()))
    s = df.iloc[order].reset_index(drop=True)
    by_user = s.groupby("user_id")

    step = s["step"].to_numpy()
    f = pd.DataFrame(index=s.index)

    # --- transaction features ---------------------------------------------------------
    f["amount_log"] = np.log1p(s["amount"])
    f["hour_of_day"] = step % 24
    f["day_of_week"] = (step // 24) % 7
    f["is_transfer"] = (s["type"] == "TRANSFER").astype(int)
    f["is_cash_out"] = (s["type"] == "CASH_OUT").astype(int)

    # cumcount() = how many rows of the same group came before this one.
    earlier_payments = by_user.cumcount()  # earlier payments by this user (any receiver)
    pair_count = s.groupby(["user_id", "receiver_id"]).cumcount()
    f["receiver_pay_count"] = pair_count
    f["new_receiver"] = (pair_count == 0).astype(int)

    # Recent burst: count this user's payments with time in [step - 6, step).
    # Because rows are sorted by user then step, one combined number "user*100000 + step"
    # is sorted too, so we can count with a fast binary search.
    key = s["user_id"].to_numpy().astype(np.int64) * 100000 + step
    f["txn_count_6h"] = np.searchsorted(key, key, side="left") - np.searchsorted(key, key - 6, side="left")

    # Sudden amount jump: amount / average of the user's earlier amounts (1.0 = no history yet).
    earlier_sum = by_user["amount"].cumsum() - s["amount"]
    earlier_avg = earlier_sum / earlier_payments.replace(0, np.nan)
    f["amount_vs_avg"] = (s["amount"] / earlier_avg).fillna(1.0).clip(upper=1000)

    # --- device feature ---------------------------------------------------------------
    # "New" only counts once the user has some history (their very first payment sets the baseline).
    has_history = earlier_payments > 0
    f["new_device"] = ((s.groupby(["user_id", "device_id"]).cumcount() == 0) & has_history).astype(int)

    # --- location features ------------------------------------------------------------
    home_code = s["home_city"].cat.codes.to_numpy()
    f["dist_from_home_km"] = rough_distance(s["device_lat"], s["device_lon"],
                                            CITY_LAT[home_code], CITY_LON[home_code])

    # Speed since the user's previous payment (device location). First payment: speed 0.
    prev_lat = by_user["device_lat"].shift(1)
    prev_lon = by_user["device_lon"].shift(1)
    prev_step = by_user["step"].shift(1)
    km = rough_distance(prev_lat, prev_lon, s["device_lat"], s["device_lon"])
    hours = (s["step"] - prev_step).clip(lower=1)  # steps are whole hours; use at least 1 hour
    f["travel_speed_kmh"] = (km / hours).fillna(0.0).clip(upper=20000)
    f["impossible_travel"] = (f["travel_speed_kmh"] > IMPOSSIBLE_SPEED_KMH).astype(int)

    f["device_ip_gap_km"] = rough_distance(s["device_lat"], s["device_lon"], s["ip_lat"], s["ip_lon"])

    f["new_city"] = ((s.groupby(["user_id", "city"], observed=True).cumcount() == 0) & has_history).astype(int)
    f["new_country"] = ((s.groupby(["user_id", "country"], observed=True).cumcount() == 0) & has_history).astype(int)
    f["travel_mode"] = s["travel_mode"].astype(int)

    # --- finish: attach the label and put rows back in the original order ----------------
    f[label] = s[label].to_numpy()
    f.index = order
    return f.sort_index()[FEATURE_COLUMNS + [label]]


if __name__ == "__main__":
    from fraud.data_prep import load_data
    from fraud.location_sim import simulate_location

    print("NOTE: location, receiver and device data are SIMULATED.")
    data = simulate_location(load_data("paysim"))
    feats = build_features(data)

    print(feats.shape)
    # Compare the average of each feature for genuine vs fraud rows: big differences = useful features.
    print(feats.groupby("isFraud").mean().T.round(3))
