"""
E1-S1: Load and clean the transaction datasets.

What this file does:
  1. Reads a fraud dataset (PaySim or Kaggle Credit Card) from the data/ folder.
  2. Cleans it (removes duplicates and rows with missing values).
  3. Prints how rare fraud is (class imbalance).
  4. Splits it into train and test sets, keeping the same fraud ratio in both.

Run it from the project root:
    venv\\Scripts\\python -m fraud.data_prep paysim
    venv\\Scripts\\python -m fraud.data_prep creditcard
"""

import sys
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

# data/ folder sits next to this package (it is not committed to Git)
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# For each dataset: its file name and the column that says "this is fraud".
DATASETS = {
    "paysim": {
        "file": "PS_20174392719_1491204439457_log.csv",
        "label": "isFraud",
    },
    "creditcard": {
        "file": "creditcard.csv",
        "label": "Class",
    },
}


def load_data(name, nrows=None, folder=DATA_DIR):
    """Read the CSV for `name` and return a cleaned DataFrame.

    nrows: read only the first N rows (handy for quick tests; PaySim has 6 million).
    """
    info = DATASETS[name]
    path = Path(folder) / info["file"]
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Download the dataset from Kaggle and put it in data/."
        )

    df = pd.read_csv(path, nrows=nrows)

    # Cleaning: identical rows add nothing, and missing values break the models.
    before = len(df)
    df = df.drop_duplicates().dropna().reset_index(drop=True)
    print(f"Loaded {name}: {before} rows, {before - len(df)} removed during cleaning.")
    return df


def show_imbalance(df, label):
    """Print how many rows are fraud. Fraud is very rare, so accuracy is misleading."""
    counts = df[label].value_counts()
    fraud = int(counts.get(1, 0))
    total = len(df)
    print(f"Fraud rows: {fraud} of {total} ({100 * fraud / total:.3f}%)")
    return fraud / total


def split_data(df, label, test_size=0.2, seed=42):
    """Split into train and test. `stratify` keeps the fraud ratio equal in both parts."""
    train, test = train_test_split(
        df, test_size=test_size, random_state=seed, stratify=df[label]
    )
    print(f"Train: {len(train)} rows, Test: {len(test)} rows")
    return train, test


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "paysim"
    label = DATASETS[name]["label"]

    data = load_data(name)
    show_imbalance(data, label)
    train_df, test_df = split_data(data, label)
    # Show that both parts have a similar fraud ratio.
    print("Train fraud %:", round(100 * train_df[label].mean(), 3))
    print("Test fraud %: ", round(100 * test_df[label].mean(), 3))
