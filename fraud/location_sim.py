"""
E1-S2: Simulated location data.

!! IMPORTANT: ALL LOCATIONS HERE ARE SIMULATED. PaySim has no location, so we invent it.
!! Any result that uses these columns says "on simulated data", never "on real data".

Why we need this:
  PaySim almost never repeats a sender (nearly every nameOrig appears once), so there is no
  real user history. We therefore make SYNTHETIC USERS and give each transaction to one of them.

What gets simulated (all with a fixed random seed, so results can be repeated):
  - Every user has a HOME city (Indian city).
  - Some users take a TRIP (a different city for a few days). Some of those trips have
    travel mode switched ON (the user told the app about the trip).
  - Genuine transactions happen at the user's current city (home, or trip city).
  - Some fraud rows are INJECTED with "impossible travel": the same user just paid 1-2 hours ago
    in one city, and now a payment appears 1500+ km away. A plane cannot do that.
  - Some of those injected rows also fake the device GPS (spoofing), so the device location
    looks local but the IP address location is far away. This gives the "device vs IP mismatch" signal.
  - RECEIVERS and DEVICES are simulated too: each user has regular receivers and a main phone;
    fraud mostly goes to new "mule" receivers and new devices. These rates are OUR ASSUMPTIONS,
    so metrics on this data are optimistic compared with the real world.
  - Fraud rows that are not injected look location-wise like normal payments.
    (So location alone cannot catch all fraud - an honest limitation.)

Run from the project root:
    venv\\Scripts\\python -m fraud.location_sim
"""

import numpy as np
import pandas as pd

# (name, country, latitude, longitude). The first 12 are Indian cities (used as home cities).
CITIES = [
    ("Chennai", "India", 13.08, 80.27),
    ("Mumbai", "India", 19.08, 72.88),
    ("Delhi", "India", 28.61, 77.21),
    ("Bengaluru", "India", 12.97, 77.59),
    ("Kolkata", "India", 22.57, 88.36),
    ("Hyderabad", "India", 17.39, 78.49),
    ("Pune", "India", 18.52, 73.86),
    ("Ahmedabad", "India", 23.02, 72.57),
    ("Jaipur", "India", 26.91, 75.79),
    ("Kochi", "India", 9.93, 76.27),
    ("Coimbatore", "India", 11.02, 76.96),
    ("Lucknow", "India", 26.85, 80.95),
    ("Dubai", "UAE", 25.20, 55.27),
    ("Singapore", "Singapore", 1.35, 103.82),
    ("London", "UK", 51.51, -0.13),
    ("New York", "USA", 40.71, -74.01),
]
CITY_NAMES = [c[0] for c in CITIES]
CITY_COUNTRY = [c[1] for c in CITIES]
CITY_LAT = np.array([c[2] for c in CITIES])
CITY_LON = np.array([c[3] for c in CITIES])
N_INDIAN = 12  # home cities are chosen from the first 12

# 6.36M PaySim payments in 31 days / 200,000 users = about one payment a day each.
# It was 5,000 users first: 40 payments a day, so the model found ordinary people suspicious.
N_USERS = 200_000

MIN_IMPOSSIBLE_KM = 1500  # injected fraud is at least this far from the user's last payment


def haversine_km(lat1, lon1, lat2, lon2):
    """Distance in km between two points on Earth (works on single numbers or numpy arrays)."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def simulate_location(df, label="isFraud", n_users=N_USERS, seed=42,
                      inject_rate=0.6, spoof_rate=0.4,
                      trip_rate=0.15, travel_mode_rate=0.7):
    """Return a copy of df with synthetic user and location columns added.

    df needs a 'step' column (hour number) and the fraud label column.
    inject_rate : share of fraud rows given impossible travel
    spoof_rate  : share of injected rows whose device GPS is faked to look local
    trip_rate   : share of users who take one trip
    travel_mode_rate : share of trips where the user switched travel mode ON
    """
    rng = np.random.default_rng(seed)
    n = len(df)
    step = df["step"].to_numpy()
    is_fraud = df[label].to_numpy() == 1

    # --- 1. Synthetic users: each transaction is given to a random user -----------------
    user = rng.integers(0, n_users, n)
    home_city = rng.integers(0, N_INDIAN, n_users)

    # --- 2. Trips: some users spend a few days (24-168 hours) in another city ----------
    max_step = int(step.max())
    has_trip = rng.random(n_users) < trip_rate
    trip_start = rng.integers(1, max(2, max_step - 168), n_users)
    trip_end = trip_start + rng.integers(24, 168, n_users)
    trip_city = rng.integers(0, len(CITIES), n_users)
    trip_city = np.where(trip_city == home_city, (trip_city + 1) % len(CITIES), trip_city)
    trip_mode = rng.random(n_users) < travel_mode_rate  # did the user switch travel mode ON?

    on_trip = has_trip[user] & (step >= trip_start[user]) & (step <= trip_end[user])
    city = np.where(on_trip, trip_city[user], home_city[user])  # where the user really is
    travel_mode = on_trip & trip_mode[user]

    # Device city and IP city start equal to the real city; fraud injection changes them below.
    device_city = city.copy()
    ip_city = city.copy()
    injected = np.zeros(n, dtype=bool)

    # --- 3. Inject impossible travel into some fraud rows -------------------------------
    # Genuine rows sorted by time, so we can quickly find "a payment made 1-2 hours earlier".
    genuine_idx = np.flatnonzero(~is_fraud)
    genuine_idx = genuine_idx[np.argsort(step[genuine_idx], kind="stable")]
    genuine_steps = step[genuine_idx]

    fraud_idx = np.flatnonzero(is_fraud)
    chosen = fraud_idx[rng.random(len(fraud_idx)) < inject_rate]

    for i in chosen:
        # Find genuine payments made 1-2 steps (hours) before this fraud row.
        lo = np.searchsorted(genuine_steps, step[i] - 2, side="left")
        hi = np.searchsorted(genuine_steps, step[i], side="left")
        if hi <= lo:
            continue  # nothing earlier (very first hours), leave this row as it is
        j = genuine_idx[rng.integers(lo, hi)]  # the earlier genuine payment

        # The fraud row now belongs to the same user as row j...
        user[i] = user[j]
        travel_mode[i] = travel_mode[j]
        # ...but happens in a city at least 1500 km from where that user just paid.
        dist = haversine_km(CITY_LAT[city[j]], CITY_LON[city[j]], CITY_LAT, CITY_LON)
        far_cities = np.flatnonzero(dist >= MIN_IMPOSSIBLE_KM)
        far = rng.choice(far_cities)
        ip_city[i] = far
        # Some attackers fake the device GPS to look local; the IP address still gives them away.
        device_city[i] = city[j] if rng.random() < spoof_rate else far
        injected[i] = True

    # --- 4. Turn cities into coordinates (small random jitter, about 2 km, so points differ) ---
    out = df.copy()
    out["user_id"] = user
    out["home_city"] = pd.Categorical.from_codes(home_city[user], CITY_NAMES)
    out["city"] = pd.Categorical.from_codes(device_city, CITY_NAMES)
    out["country"] = pd.Categorical(np.array(CITY_COUNTRY)[device_city])
    out["device_lat"] = CITY_LAT[device_city] + rng.normal(0, 0.02, n)
    out["device_lon"] = CITY_LON[device_city] + rng.normal(0, 0.02, n)
    out["ip_lat"] = CITY_LAT[ip_city] + rng.normal(0, 0.1, n)  # IP locations are less exact
    out["ip_lon"] = CITY_LON[ip_city] + rng.normal(0, 0.1, n)
    out["travel_mode"] = travel_mode
    out["injected_impossible_travel"] = injected

    # --- 5. Receivers and devices (also SIMULATED: PaySim's receivers rarely repeat and it has no device) ---
    # Each user has 15 regular receivers; favourites (low numbers) get more payments.
    # The three kinds of receiver use separate number ranges, so they can never be mixed up.
    regular = user * 1000 + (15 * rng.random(n) ** 2).astype(int)
    brand_new = 10_000_000_000 + rng.integers(0, 1_000_000, n)  # a random receiver never paid before
    mule = 20_000_000_000 + rng.integers(0, 500, n)             # small pool of mule accounts used by fraudsters
    roll = rng.random(n)
    receiver = np.where(is_fraud,
                        np.where(roll < 0.8, mule, regular),        # fraud: 80% go to a mule account
                        np.where(roll < 0.15, brand_new, regular))  # genuine: 15% go to a new receiver
    out["receiver_id"] = receiver

    # Each user has one main phone; 10% of users also use a second device now and then.
    has_second = rng.random(n_users) < 0.1
    use_second = has_second[user] & (rng.random(n) < 0.3)
    own_device = np.where(use_second, user + n_users, user)
    attacker_device = 30_000_000 + rng.integers(0, 1_000_000, n)  # a device the user has never used
    # Injected fraud almost always comes from a new device, other fraud less often.
    use_attacker = is_fraud & (rng.random(n) < np.where(injected, 0.85, 0.4))
    out["device_id"] = np.where(use_attacker, attacker_device, own_device)
    return out


if __name__ == "__main__":
    from fraud.data_prep import load_data

    print("NOTE: all location columns below are SIMULATED, not real.")
    data = load_data("paysim")
    data = simulate_location(data)

    fraud = data[data["isFraud"] == 1]
    print("Users:", data["user_id"].nunique())
    print("Fraud rows:", len(fraud))
    print("  with injected impossible travel:", int(fraud["injected_impossible_travel"].sum()))
    mismatch = haversine_km(fraud["device_lat"], fraud["device_lon"], fraud["ip_lat"], fraud["ip_lon"]) > 500
    print("  with device vs IP mismatch (>500 km):", int(mismatch.sum()))
    print("Transactions made while travel mode is ON:", int(data["travel_mode"].sum()))
    print(data[["user_id", "home_city", "city", "country", "device_lat", "device_lon", "travel_mode"]].head())
