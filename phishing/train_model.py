"""
E2-S2: Train the model that gives a URL a phishing probability.

What this file does:
  1. Loads data/malicious_phish.csv and keeps only "benign" and "phishing" links.
  2. Cleans each URL (no scheme, no www.) and removes duplicates.
  3. Turns every URL into two kinds of input. The URLs are NEVER opened.
       - character chunks: every run of 3 to 5 characters, such as "log" or ".php"
       - warning signs: the E2-S1 features
  4. Trains logistic regression on both together. Every chunk and sign gets a weight; the weights
     found in a URL are added up and squashed into a probability from 0 to 1.
  5. Tests it two ways, next to a comparison model that sees only the warning signs:
       random split - the usual way, but the same website can be in both train and test;
       new websites - no website is in both, closer to meeting a brand new phishing site.
  6. Saves the model.

no_https is left out: after cleaning, the URL no longer says whether it used https.

Run from the project root:
    venv\\Scripts\\python -m phishing.train_model              (all rows, a few minutes)
    venv\\Scripts\\python -m phishing.train_model 50000        (random 50000 rows, quick)
"""

import sys
from pathlib import Path

import joblib
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from phishing.features import (FEATURE_COLUMNS, clean_url, extract_features, is_ip,
                               registered_domain, split_url)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "malicious_phish.csv"
MODEL_PATH = Path(__file__).resolve().parent / "models" / "url_model.pkl"  # *.pkl is git-ignored
MODEL_COLUMNS = [name for name in FEATURE_COLUMNS if name != "no_https"]
# Warning signs are multiplied by this so that they do not drown out the many small chunk values.
SIGN_WEIGHT = 0.3


def prepare_data(raw):
    """Keep benign/phishing rows, clean the URLs, drop duplicates. Label 1 = phishing."""
    data = raw[raw["type"].isin(["benign", "phishing"])].copy()
    data["url"] = data["url"].map(clean_url)
    data["label"] = (data["type"] == "phishing").astype(int)
    # A URL marked both benign and phishing cannot be trusted either way, so remove every copy.
    conflicting = data.groupby("url")["label"].transform("nunique") > 1
    data = data[~conflicting & (data["url"] != "")].drop_duplicates("url")
    return data[["url", "label"]].reset_index(drop=True)


def website_of(url):
    """The website a URL belongs to, used to keep each website on one side of the split."""
    host = split_url(url)[1]
    return host if is_ip(host) else registered_domain(host)


def build_table(urls):
    """One row of features per URL."""
    return pd.DataFrame([extract_features(url) for url in urls])[MODEL_COLUMNS]


def make_comparison():
    """XGBoost on the warning signs only, to show how much the character chunks add."""
    return XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, tree_method="hist",
                         random_state=42, n_jobs=-1)


def evaluate(name, y_true, probabilities):
    """Print and return the metrics, calling a link phishing when the probability is 0.5 or more."""
    predicted = (probabilities >= 0.5).astype(int)
    result = {
        "accuracy": accuracy_score(y_true, predicted),
        "precision": precision_score(y_true, predicted, zero_division=0),
        "recall": recall_score(y_true, predicted, zero_division=0),
        "f1": f1_score(y_true, predicted, zero_division=0),
    }
    print(f"  {name:<20} " + " | ".join(f"{k} {v:.4f}" for k, v in result.items()))
    return result


def join_inputs(vectorizer, scaler, urls, signs):
    """Put the chunk columns and the warning-sign columns side by side."""
    return hstack([vectorizer.transform(urls), csr_matrix(scaler.transform(signs) * SIGN_WEIGHT)]).tocsr()


def train(urls, labels):
    """Learn from cleaned URLs. Returns everything needed to score new ones."""
    # TF-IDF: a chunk counts more if it is in this URL but rare in other URLs.
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=5,
                                 max_features=200_000, sublinear_tf=True)
    vectorizer.fit(urls)
    signs = build_table(urls)
    scaler = StandardScaler().fit(signs)  # puts all signs on a similar scale
    # No class weights: about 1 in 5 links is phishing, which is not extreme, and without weights
    # the probabilities stay meaningful for the open / warn / block limits in E2-S4.
    model = LogisticRegression(C=5, solver="liblinear", max_iter=2000)
    model.fit(join_inputs(vectorizer, scaler, urls, signs), labels)
    return {"vectorizer": vectorizer, "scaler": scaler, "model": model, "features": MODEL_COLUMNS}


def phishing_probability(saved, urls):
    """Probability (0 to 1) that each URL is phishing. `urls` are cleaned here."""
    cleaned = [clean_url(url) for url in urls]
    inputs = join_inputs(saved["vectorizer"], saved["scaler"], cleaned, build_table(cleaned))
    return saved["model"].predict_proba(inputs)[:, 1]


def compare(urls, labels, train_rows, test_rows):
    """Train on train_rows, score on test_rows. Returns the main model."""
    train_urls, test_urls = urls.iloc[train_rows], urls.iloc[test_rows]
    y_train, y_test = labels.iloc[train_rows], labels.iloc[test_rows]

    other = make_comparison().fit(build_table(train_urls), y_train)
    evaluate("Warning signs only", y_test, other.predict_proba(build_table(test_urls))[:, 1])

    saved = train(train_urls, y_train)
    evaluate("Chunks + signs", y_test, phishing_probability(saved, test_urls))
    return saved


def save_model(saved, path=MODEL_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(saved, path)
    print("Saved model to", path)


if __name__ == "__main__":
    raw = pd.read_csv(DATA_PATH)
    if len(sys.argv) > 1:
        raw = raw.sample(int(sys.argv[1]), random_state=42)

    data = prepare_data(raw)
    print(f"URLs: {len(data)}   phishing: {int(data['label'].sum())} ({100 * data['label'].mean():.1f}%)")
    urls, y = data["url"], data["label"]
    print(f"A model that always says 'safe' would already score accuracy {1 - y.mean():.4f}.")

    print("\nRandom split (80/20):")
    train_rows, test_rows = train_test_split(range(len(data)), test_size=0.2, random_state=42, stratify=y)
    compare(urls, y, train_rows, test_rows)

    print("\nNew websites only (no website in both train and test):")
    groups = data["url"].map(website_of)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_rows, test_rows = next(splitter.split(urls, y, groups))
    saved = compare(urls, y, train_rows, test_rows)

    # We save the model from the stricter split, so its printed metrics describe the saved file.
    save_model(saved)

    # The strongest weights. Positive pushes towards phishing, negative towards safe.
    names = list(saved["vectorizer"].get_feature_names_out()) + MODEL_COLUMNS
    ranked = sorted(zip(saved["model"].coef_[0], names))
    print("\nPushes towards phishing:", [name for _, name in ranked[-10:][::-1]])
    print("Pushes towards safe:    ", [name for _, name in ranked[:10]])

    # Sanity check on links that are certainly safe or made-up phishing. Text only, never opened.
    print("\nSpot check (phishing probability):")
    samples = ["https://www.hdfcbank.com", "https://www.google.com", "https://en.wikipedia.org/wiki/Bank",
               "https://www.hdfcbank.com/personal/pay/cards", "http://192.0.2.44/sbi/login.php",
               "http://hdfcbank-kyc-update.example/verify-account"]
    reloaded = joblib.load(MODEL_PATH)  # also proves the saved file loads
    probabilities = phishing_probability(reloaded, samples)
    for url, probability in zip(samples, probabilities):
        print(f"  {probability:.3f}  {url}")
