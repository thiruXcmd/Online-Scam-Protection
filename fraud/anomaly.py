"""
E1-S5: Isolation Forest, an "unusual payment" detector.

Idea: XGBoost only knows the fraud patterns it saw labelled in training. Isolation Forest never
sees the labels. It builds random trees and checks how quickly each payment gets isolated:
odd payments (rare feature combinations) are isolated in few splits, so they get a high anomaly
score. That means it can flag a NEW kind of fraud that XGBoost was never taught.

What this file does:
  1. Trains an Isolation Forest on the same features (labels are NOT used).
  2. Turns its raw output into a 0-1 anomaly score.
  3. Compares: Isolation Forest alone, XGBoost alone, and a blend of the two on the test set.

Run from the project root (needs fraud/models/xgb_fraud.pkl from E1-S4):
    venv\\Scripts\\python -m fraud.anomaly              (all rows)
    venv\\Scripts\\python -m fraud.anomaly 500000       (quick)
"""

import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score

from fraud.features import FEATURE_COLUMNS
from fraud.train_model import MODEL_PATH, split_features

ISO_PATH = Path(__file__).resolve().parent / "models" / "iso_forest.pkl"  # *.pkl is git-ignored
BLEND_WEIGHTS = [0.0, 0.1, 0.2, 0.3]  # share of the final score that comes from the anomaly score


def train_isolation_forest(X_train, seed=42):
    """Fit on the training features only. contamination is a guess of the odd fraction (fraud is ~0.1%)."""
    iso = IsolationForest(n_estimators=100, contamination=0.002, random_state=seed, n_jobs=-1)
    iso.fit(X_train)
    # Raw score_samples is higher for NORMAL rows, so flip it: higher = more unusual.
    train_raw = -iso.score_samples(X_train)
    return iso, np.sort(train_raw)


def anomaly_score(iso, sorted_train_raw, X):
    """Anomaly score in 0..1 = the share of training payments that look LESS unusual than this one."""
    raw = -iso.score_samples(X)
    return np.searchsorted(sorted_train_raw, raw) / len(sorted_train_raw)


def compare(y_test, xgb_scores, iso_scores):
    """Print PR-AUC for each option and how many XGBoost misses the anomaly score would catch."""
    print("\nPR-AUC on the test set (higher is better):")
    print(f"  Isolation Forest alone   {average_precision_score(y_test, iso_scores):.4f}")
    for w in BLEND_WEIGHTS:
        blend = (1 - w) * xgb_scores + w * iso_scores
        label = "XGBoost alone" if w == 0 else f"Blend {int(w * 100)}% anomaly"
        print(f"  {label:<24} {average_precision_score(y_test, blend):.4f}")

    # Frauds XGBoost gave a low score (it "missed" them): does the anomaly score still rank them high?
    missed = (y_test.to_numpy() == 1) & (xgb_scores < 0.5)
    print(f"\nFrauds XGBoost scores below 0.5: {int(missed.sum())} of {int(y_test.sum())}")
    for top in (0.95, 0.99):
        caught = int((iso_scores[missed] >= top).sum())
        flagged = int((iso_scores >= top).sum())
        print(f"  Anomaly score in top {int(round((1 - top) * 100))}% catches {caught} of them "
              f"(but flags {flagged} payments in total)")


if __name__ == "__main__":
    from fraud.data_prep import load_data
    from fraud.features import build_features
    from fraud.location_sim import simulate_location

    rows = int(sys.argv[1]) if len(sys.argv) > 1 else None
    print("NOTE: location, receiver and device data are SIMULATED, so these numbers are a prototype result.")
    feats = build_features(simulate_location(load_data("paysim", nrows=rows)))

    # Same split (same seed) as E1-S4, so the test rows are the ones XGBoost never saw.
    X_train, X_test, y_train, y_test = split_features(feats)
    iso, sorted_train_raw = train_isolation_forest(X_train)
    iso_scores = anomaly_score(iso, sorted_train_raw, X_test)

    saved = joblib.load(MODEL_PATH)
    xgb_scores = saved["model"].predict_proba(X_test[FEATURE_COLUMNS])[:, 1]
    compare(y_test, xgb_scores, iso_scores)

    ISO_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": iso, "sorted_train_raw": sorted_train_raw, "features": FEATURE_COLUMNS}, ISO_PATH)
    print("\nSaved Isolation Forest to", ISO_PATH)
