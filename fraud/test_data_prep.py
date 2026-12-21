"""Small test for fraud/data_prep.py. Uses a tiny fake CSV, so no real dataset is needed.
Run:  venv\\Scripts\\python -m pytest fraud
"""

import pandas as pd

from fraud.data_prep import load_data, show_imbalance, split_data


def make_fake_csv(folder):
    # 100 rows: 5 fraud, plus one duplicate row and one row with a missing value.
    rows = [{"amount": i, "isFraud": 1 if i < 5 else 0} for i in range(100)]
    rows.append(rows[10])                              # duplicate
    rows.append({"amount": None, "isFraud": 0})        # missing value
    pd.DataFrame(rows).to_csv(folder / "PS_20174392719_1491204439457_log.csv", index=False)


def test_clean_and_split(tmp_path):
    make_fake_csv(tmp_path)
    df = load_data("paysim", folder=tmp_path)
    assert len(df) == 100                              # duplicate and missing row removed

    assert abs(show_imbalance(df, "isFraud") - 0.05) < 1e-9

    train, test = split_data(df, "isFraud")
    assert len(train) == 80 and len(test) == 20
    assert train["isFraud"].mean() == test["isFraud"].mean() == 0.05   # ratio kept
