"""Tests for fraud/anomaly.py: an obvious outlier must get a higher anomaly score than normal rows.
Run:  venv\\Scripts\\python -m pytest fraud
"""

import numpy as np
import pandas as pd

from fraud.anomaly import anomaly_score, train_isolation_forest


def test_outlier_scores_higher_than_normal_rows():
    rng = np.random.default_rng(0)
    normal = pd.DataFrame(rng.normal(0, 1, (2000, 3)), columns=list("abc"))
    outlier = pd.DataFrame([[15.0, 15.0, 15.0]], columns=list("abc"))

    iso, sorted_raw = train_isolation_forest(normal)
    scores = anomaly_score(iso, sorted_raw, pd.concat([normal.head(200), outlier]))

    assert scores.min() >= 0 and scores.max() <= 1
    assert scores[-1] > 0.99               # the outlier is more unusual than almost every training row
    assert scores[-1] > scores[:-1].mean() # and clearly above the normal rows
