"""
E2-S4: The function the app calls before opening a link. It answers "open", "warn" or "block".

Order of the checks:
  1. Blocklisted link: block at once, the model is not needed.
  2. Otherwise: score = model probability + rule points (never more than 1).
  3. score below WARN_AT: open.  From WARN_AT: warn.  From BLOCK_AT: block.

!! SAFETY: the link is NEVER opened, fetched or looked up. We only read the characters in it.

How the limits were chosen is written in docs/SPRINT_LOG.md (see phishing/tune_thresholds.py).

Run a demo from the project root (needs the model from phishing.train_model):
    venv\\Scripts\\python -m phishing.predict
To check a list of links from a text or CSV file (for example a PhishTank download):
    venv\\Scripts\\python -m phishing.predict data/phishtank.csv 10
"""

import sys

import joblib
import pandas as pd

from phishing.rules import add_points, check_rules, load_blocklist
from phishing.train_model import MODEL_PATH, phishing_probability

WARN_AT = 0.4
BLOCK_AT = 0.85

_loaded = None  # the model is read from disk once and then reused


def get_model():
    global _loaded
    if _loaded is None:
        _loaded = joblib.load(MODEL_PATH)
    return _loaded


def action_for(score):
    if score >= BLOCK_AT:
        return "block"
    return "warn" if score >= WARN_AT else "open"


def check_link(url, model=None, blocklist=None):
    """Return {"action": "open" / "warn" / "block", "score": 0 to 1, "reasons": [...]}.

    `model` and `blocklist` are only passed in by tests; the app leaves them out.
    """
    rules = check_rules(url, load_blocklist() if blocklist is None else blocklist)
    if rules["verdict"] == "block":
        return {"action": "block", "score": 1.0, "reasons": rules["reasons"]}

    probability = float(phishing_probability(model or get_model(), [url])[0])
    score = add_points(probability, rules["points"])
    action = action_for(score)
    reasons = rules["reasons"]
    if action != "open" and probability >= WARN_AT:
        reasons = reasons + ["the text of the link resembles known phishing links"]
    return {"action": action, "score": round(score, 3), "reasons": reasons}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # A CSV with a "url" column (PhishTank's format), newest first.
        count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        urls = list(pd.read_csv(sys.argv[1])["url"])
        results = [check_link(url) for url in urls[:count]]
    else:
        # All made-up examples. 192.0.2.x and .example are reserved and lead nowhere.
        urls = ["https://www.hdfcbank.com/personal",
                "https://en.wikipedia.org/wiki/Bank",
                "http://192.0.2.44/sbi/login.php",
                "https://hdfcbank-kyc-update.example/verify-account",
                "https://pay.free-gift.example/claim"]
        results = [check_link(url) for url in urls]

    for url, result in zip(urls, results):
        # "hxxp" stops the terminal from turning a real bad link into something clickable.
        print(f"{result['action']:<6} {result['score']:.3f}  {url.replace('http', 'hxxp')}")
