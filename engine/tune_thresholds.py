"""
E4-S1: Compare limits for the decision engine, using real model scores.

The limits must not be chosen on the test payments, or the test result would look too good.
The split is the same as in fraud/train_model.py:

  fit (64%)         a model learns from these
  validation (16%)  the limits are compared on these
  test (20%)        only used at the end, with the saved model and the limits the app uses

Location, receiver and device data are SIMULATED, so these are prototype results.

Run from the project root (about 4 minutes, all 6 million payments; fraud is too rare for a sample):
    venv\\Scripts\\python -m engine.tune_thresholds
"""

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split

from engine.config import BLOCK_FROM, MIN_HISTORY
from engine.decide import decide
from fraud.data_prep import load_data
from fraud.features import build_features
from fraud.location_sim import simulate_location
from fraud.train_model import MODEL_PATH, make_xgboost, split_features


def count_earlier_payments(data):
    """How many payments the same user made before each payment (same order as build_features)."""
    return data.sort_values(["user_id", "step"], kind="stable").groupby("user_id").cumcount()


def show_limits(scores, fraud):
    """For each limit: who is at or above it, and how much of that is really fraud."""
    for limit in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.96, 0.97, 0.99):
        above = scores >= limit
        print(f"  {limit:<5} genuine {100 * above[~fraud].mean():6.3f}%   "
              f"fraud {100 * above[fraud].mean():5.1f}%   precision {fraud[above].mean():.3f}")


def show_new_users(scores, fraud, earlier):
    """Are blocks right for users with a short history?"""
    for low, high in ((0, 1), (1, 5), (5, 20), (20, 100), (100, 10**9)):
        blocked = (scores >= BLOCK_FROM) & (earlier >= low) & (earlier < high)
        print(f"  {low} to {high - 1} earlier payments: {int((blocked & fraud).sum())} fraud and "
              f"{int((blocked & ~fraud).sum())} genuine at or above {BLOCK_FROM}")


def show_actions(scores, fraud, earlier):
    """What the engine does with every payment, using the limits in config.py."""
    actions = pd.Series([decide(s, e)["action"] for s, e in zip(scores, earlier)], index=scores.index)
    for action in ("approve", "verify", "block"):
        chosen = actions == action
        print(f"  {action:<8} genuine {int((chosen & ~fraud).sum()):>9} ({100 * chosen[~fraud].mean():6.3f}%)   "
              f"fraud {int((chosen & fraud).sum()):>5} ({100 * chosen[fraud].mean():5.1f}%)")


def score_with(model, X):
    return pd.Series(model.predict_proba(X)[:, 1].astype(float), index=X.index)


if __name__ == "__main__":
    data = simulate_location(load_data("paysim"))
    earlier = count_earlier_payments(data)
    X_train, X_test, y_train, y_test = split_features(build_features(data))
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_train, y_train, test_size=0.2, random_state=42, stratify=y_train)

    scores, fraud = score_with(make_xgboost(y_fit).fit(X_fit, y_fit), X_val), y_val == 1
    print(f"\nVALIDATION: {int((~fraud).sum())} genuine, {int(fraud.sum())} fraud. Share at or above each limit:")
    show_limits(scores, fraud)
    print(f"\nVALIDATION, short history (why MIN_HISTORY = {MIN_HISTORY}):")
    show_new_users(scores, fraud, earlier.loc[X_val.index])

    # The final check, with the saved model and the limits the app really uses.
    scores, fraud = score_with(joblib.load(MODEL_PATH)["model"], X_test), y_test == 1
    print(f"\nTEST with the saved model: {int((~fraud).sum())} genuine, {int(fraud.sum())} fraud")
    show_actions(scores, fraud, earlier.loc[X_test.index])
