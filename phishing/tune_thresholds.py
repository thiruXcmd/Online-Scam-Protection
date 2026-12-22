"""
E2-S4: Choose the warn and block limits, using precision and recall.

The limits must not be chosen on the test links, or the test result would look better than it is.
So the training websites are split again:

  fit (64%)         a model learns from these
  validation (16%)  the limits (and rule points) are compared on these
  test (20%)        only used at the end, with the saved model, to report the result

No website is in two parts. URLs are only read as text.

Run from the project root (a few minutes):
    venv\\Scripts\\python -m phishing.tune_thresholds
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from phishing.features import looks_like_brand, split_url
from phishing.rules import LOOKALIKE_POINTS, add_points, rule_hits
from phishing.train_model import (DATA_PATH, MODEL_PATH, phishing_probability, prepare_data, train,
                                  website_of)


def split_by_website(data):
    """80/20 split with each website on one side only. Same seed as train_model.py."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    first, second = next(splitter.split(data, groups=data["url"].map(website_of)))
    return data.iloc[first], data.iloc[second]


def scores_with_rules(probabilities, urls, lookalike_points):
    """Model probability plus rule points, trying a different value for the lookalike rule."""
    scores = []
    for probability, url in zip(probabilities, urls):
        points = sum(p for _, p in rule_hits(url))
        if looks_like_brand(split_url(url)[1]):
            points += lookalike_points - LOOKALIKE_POINTS
        scores.append(add_points(probability, points))
    return np.array(scores)


def report(scores, labels, limit):
    """Precision, recall and the share of safe links wrongly stopped at this limit."""
    flagged = scores >= limit
    caught = int((flagged & (labels == 1)).sum())
    precision = caught / max(flagged.sum(), 1)
    recall = caught / (labels == 1).sum()
    false_alarms = (flagged & (labels == 0)).sum() / (labels == 0).sum()
    return f"precision {precision:.3f}  recall {recall:.3f}  safe links flagged {100 * false_alarms:5.2f}%"


if __name__ == "__main__":
    data = prepare_data(pd.read_csv(DATA_PATH))
    train_data, test_data = split_by_website(data)
    fit_data, val_data = split_by_website(train_data)

    model = train(fit_data["url"], fit_data["label"])
    probabilities = phishing_probability(model, val_data["url"])
    labels = val_data["label"].to_numpy()

    print(f"VALIDATION: {len(val_data)} links, {int(labels.sum())} phishing")
    for lookalike_points in (0.0, 0.2, 0.4):
        scores = scores_with_rules(probabilities, val_data["url"], lookalike_points)
        print(f"\nLookalike rule points = {lookalike_points}")
        for limit in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95):
            print(f"  limit {limit:<5} {report(scores, labels, limit)}")

    # The final check, with the limits and rule points that the app really uses.
    from phishing.predict import BLOCK_AT, WARN_AT

    saved = joblib.load(MODEL_PATH)
    scores = scores_with_rules(phishing_probability(saved, test_data["url"]), test_data["url"],
                               LOOKALIKE_POINTS)
    labels = test_data["label"].to_numpy()
    print(f"\nTEST with the saved model: {len(test_data)} links, {int(labels.sum())} phishing")
    print(f"  warn or block (>= {WARN_AT}):  {report(scores, labels, WARN_AT)}")
    print(f"  block         (>= {BLOCK_AT}): {report(scores, labels, BLOCK_AT)}")
