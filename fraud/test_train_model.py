"""Tests for fraud/train_model.py on a small made-up feature table (fraud is rare and learnable).
Run:  venv\\Scripts\\python -m pytest fraud
"""

import numpy as np
import pandas as pd

from fraud.features import FEATURE_COLUMNS
from fraud.train_model import LABEL, best_f1_threshold, save_model, train_and_compare


def make_feats(n=4000, seed=0):
    """Random features; fraud (about 2%) is the rows with impossible travel + a new device."""
    rng = np.random.default_rng(seed)
    f = pd.DataFrame(rng.random((n, len(FEATURE_COLUMNS))), columns=FEATURE_COLUMNS)
    fraud = rng.random(n) < 0.02
    f.loc[fraud, "impossible_travel"] = 1.0
    f.loc[fraud, "new_device"] = 1.0
    f.loc[~fraud, ["impossible_travel", "new_device"]] = 0.0
    f[LABEL] = fraud.astype(int)
    return f


def test_xgboost_beats_chance_and_saves(tmp_path):
    model, threshold, results = train_and_compare(make_feats())
    # Fraud is ~2% of rows, so a random model has PR-AUC about 0.02. A working model is far higher.
    assert results["XGBoost"]["pr_auc"] > 0.8
    assert results["XGBoost"]["recall"] > 0.8
    assert 0 <= threshold <= 1

    path = tmp_path / "m.pkl"
    save_model(model, threshold, path)
    assert path.exists()


def test_best_threshold_separates_scores():
    y = np.array([0, 0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.8, 0.9])
    assert 0.3 < best_f1_threshold(y, scores) <= 0.8
