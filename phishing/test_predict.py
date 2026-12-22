"""Tests for phishing/predict.py with a tiny model trained on made-up links.
Run:  venv\\Scripts\\python -m pytest phishing
"""

from phishing.predict import action_for, check_link
from phishing.train_model import train

URLS = [f"shop{i}.example/item" for i in range(100)] + [f"sbi-kyc{i}.example/verify" for i in range(100)]
MODEL = train(URLS, [0] * 100 + [1] * 100)


def test_limits():
    assert [action_for(s) for s in (0.0, 0.39, 0.4, 0.84, 0.85, 1.0)] == [
        "open", "open", "warn", "warn", "block", "block"]


def test_safe_link_opens_and_bad_link_does_not():
    assert check_link("shop7.example/item", MODEL, set())["action"] == "open"
    bad = check_link("http://sbi-kyc7.example/verify", MODEL, set())
    assert bad["action"] == "block" and bad["reasons"]


def test_blocklist_blocks_even_a_safe_looking_link():
    result = check_link("shop7.example/item", MODEL, {("shop7.example", "")})
    assert result["action"] == "block" and result["score"] == 1.0
