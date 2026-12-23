"""
E6-S1: Does travel mode really reduce false alarms, and what does it cost?

We take test payments made away from home and score each one TWICE with the saved model: with the
travel mode feature set to 0 and set to 1. Nothing else changes, so every difference comes from
travel mode.

  genuine payments : fewer checks and blocks = the benefit
  fraud            : fewer checks and blocks = the cost (a thief in a "travelling" account)

Trips, travel mode and locations are SIMULATED, so this shows how the prototype behaves, not what
would happen with real travellers.

Run from the project root (all 6 million payments; fraud is too rare for a sample):
    venv\\Scripts\\python -m engine.measure_travel_mode
"""

import joblib
import pandas as pd

from engine.decide import decide
from engine.tune_thresholds import count_earlier_payments, score_with
from fraud.data_prep import load_data
from fraud.features import build_features
from fraud.location_sim import simulate_location
from fraud.train_model import MODEL_PATH, split_features


def actions_with(model, X, earlier, travel_mode):
    """The engine's decision for every payment, as if travel mode was on (1) or off (0) for all."""
    scores = score_with(model, X.assign(travel_mode=travel_mode))
    return pd.Series([decide(s, e)["action"] for s, e in zip(scores, earlier)], index=X.index)


def show(title, model, X, earlier):
    print(f"\n{title}: {len(X)} payments")
    for travel_mode, name in ((0, "off"), (1, "on")):
        actions = actions_with(model, X, earlier.loc[X.index], travel_mode)
        parts = [f"{action} {int((actions == action).sum())} ({100 * (actions == action).mean():.2f}%)"
                 for action in ("approve", "verify", "block")]
        print(f"  travel mode {name:<3}: " + "   ".join(parts))


if __name__ == "__main__":
    data = simulate_location(load_data("paysim"))
    earlier = count_earlier_payments(data)
    _, X, _, y = split_features(build_features(data))   # the test payments only
    model = joblib.load(MODEL_PATH)["model"]

    away, jump = X["dist_from_home_km"] > 0, X["impossible_travel"] == 1
    for label, kind in ((0, "GENUINE"), (1, "FRAUD")):
        show(f"{kind}, away from home", model, X[away & (y == label)], earlier)
        show(f"{kind}, away from home and impossible travel", model, X[away & jump & (y == label)], earlier)
        real = X[away & (y == label)]["travel_mode"]
        print(f"  (in the simulation travel mode was really on for {int(real.sum())} of these {len(real)} away payments)")
