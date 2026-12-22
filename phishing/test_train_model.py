"""Tests for phishing/train_model.py on a few made-up URLs, so no dataset is needed.
Run:  venv\\Scripts\\python -m pytest phishing
"""

import joblib
import pandas as pd

from phishing.features import clean_url
from phishing.train_model import MODEL_COLUMNS, phishing_probability, prepare_data, save_model, train


def test_clean_url():
    assert clean_url("HTTPS://WWW.Example.com/") == "Example.com"
    assert clean_url("example.com/a") == "example.com/a"


def test_prepare_data_drops_other_types_duplicates_and_conflicts():
    raw = pd.DataFrame({
        "url": ["http://www.a.example", "a.example/", "b.example", "b.example", "c.example", "d.example"],
        "type": ["benign", "benign", "benign", "phishing", "phishing", "malware"],
    })
    data = prepare_data(raw)
    assert list(data["url"]) == ["a.example", "c.example"]
    assert list(data["label"]) == [0, 1]


def test_model_learns_saves_and_reloads(tmp_path):
    urls = [f"shop{i}.example/item" for i in range(100)] + [f"sbi-kyc{i}.example/verify" for i in range(100)]
    path = tmp_path / "m.pkl"
    save_model(train(urls, [0] * 100 + [1] * 100), path)
    saved = joblib.load(path)
    assert saved["features"] == MODEL_COLUMNS and "no_https" not in MODEL_COLUMNS
    # The scheme and www. are removed before scoring, so they cannot change the result.
    safe, bad, bad_again = phishing_probability(
        saved, ["shop7.example/item", "sbi-kyc7.example/verify", "https://www.sbi-kyc7.example/verify"])
    assert safe < 0.5 < bad == bad_again
