"""
E1-S4: Train the XGBoost fraud model and compare it with a simple baseline.

What this file does:
  1. Builds the feature table (E1-S1 load -> E1-S2 simulate location -> E1-S3 features).
  2. Splits it into train and test (stratified, so both keep the same tiny fraud ratio).
  3. Trains a BASELINE (logistic regression) and the MAIN model (XGBoost).
  4. Handles the imbalance with CLASS WEIGHTS, applied to the training data only.
  5. Reports precision, recall, F1 and PR-AUC. We never report accuracy: with 0.13% fraud a
     model that says "never fraud" would score 99.87% accuracy and catch nothing.
  6. Saves the XGBoost model to disk for E1-S6 (the predict function).

Why class weights and not SMOTE?
  SMOTE invents fake fraud rows. Class weights simply tell the model "one missed fraud costs as
  much as ~770 missed genuine payments". It is simpler to explain and never touches the test data.

Run from the project root:
    venv\\Scripts\\python -m fraud.train_model              (all 6 million rows, takes a while)
    venv\\Scripts\\python -m fraud.train_model 500000       (first 500000 rows, quick)
"""

import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, f1_score, precision_score,
                             recall_score, precision_recall_curve)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from fraud.features import FEATURE_COLUMNS

LABEL = "isFraud"
MODEL_PATH = Path(__file__).resolve().parent / "models" / "xgb_fraud.pkl"  # *.pkl is git-ignored


def split_features(feats, test_size=0.2, seed=42):
    """Stratified train/test split. Returns X_train, X_test, y_train, y_test."""
    X, y = feats[FEATURE_COLUMNS], feats[LABEL]
    return train_test_split(X, y, test_size=test_size, random_state=seed, stratify=y)


def make_baseline():
    """Simple model to beat: scaled logistic regression with balanced class weights."""
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(class_weight="balanced", max_iter=1000),
    )


def make_xgboost(y_train, seed=42):
    """Main model. scale_pos_weight = genuine/fraud ratio in the TRAINING data = the class weight."""
    fraud = int(y_train.sum())
    weight = (len(y_train) - fraud) / max(fraud, 1)
    return XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.1,
        scale_pos_weight=weight,   # imbalance handling
        eval_metric="aucpr",       # judge training by PR-AUC, not accuracy
        tree_method="hist",        # fast on millions of rows
        random_state=seed,
        n_jobs=-1,
    )


def best_f1_threshold(y_true, scores):
    """Score cut-off with the best F1. Pick it on VALIDATION data, never on the test set."""
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    return float(thresholds[np.argmax(f1)])


def evaluate(name, y_true, scores, threshold):
    """Print and return the fraud metrics. PR-AUC does not depend on the threshold."""
    pred = (scores >= threshold).astype(int)
    result = {
        "pr_auc": average_precision_score(y_true, scores),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred, zero_division=0),
        "f1": f1_score(y_true, pred, zero_division=0),
    }
    print(f"{name:<22} PR-AUC {result['pr_auc']:.4f} | precision {result['precision']:.4f} | "
          f"recall {result['recall']:.4f} | F1 {result['f1']:.4f} | threshold {threshold:.3f}")
    return result


def train_and_compare(feats, seed=42):
    """Train baseline + XGBoost, print the comparison on the test set, return (xgb_model, results)."""
    X_train, X_test, y_train, y_test = split_features(feats, seed=seed)
    # Hold out part of the TRAIN data to choose the threshold (so the test set stays untouched).
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_train, y_train, test_size=0.2, random_state=seed, stratify=y_train)
    print(f"Train fraud: {int(y_train.sum())} / {len(y_train)}   Test fraud: {int(y_test.sum())} / {len(y_test)}")

    results = {}
    for name, model in [("Baseline (logistic)", make_baseline()), ("XGBoost", make_xgboost(y_fit, seed))]:
        model.fit(X_fit, y_fit)                                  # learn on the training part
        threshold = best_f1_threshold(y_val, model.predict_proba(X_val)[:, 1])
        # Refit on all training data, then score the untouched test set once.
        if name == "XGBoost":
            model = make_xgboost(y_train, seed)
        model.fit(X_train, y_train)
        results[name] = evaluate(name, y_test, model.predict_proba(X_test)[:, 1], threshold)
        if name == "XGBoost":
            xgb, xgb_threshold = model, threshold
    return xgb, xgb_threshold, results


def save_model(model, threshold, path=MODEL_PATH):
    """Save the model and its tuned threshold together so predict (E1-S6) can reload them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEATURE_COLUMNS, "threshold": threshold}, path)
    print("Saved model to", path)


if __name__ == "__main__":
    from fraud.data_prep import load_data
    from fraud.features import build_features
    from fraud.location_sim import simulate_location

    rows = int(sys.argv[1]) if len(sys.argv) > 1 else None
    print("NOTE: location, receiver and device data are SIMULATED, so these numbers are a prototype result.")
    data = simulate_location(load_data("paysim", nrows=rows))
    feats = build_features(data)

    model, threshold, _ = train_and_compare(feats)
    save_model(model, threshold)

    # Which features did XGBoost lean on?
    print("\nTop features (XGBoost importance):")
    ranked = sorted(zip(FEATURE_COLUMNS, model.feature_importances_), key=lambda p: -p[1])
    for feat, imp in ranked[:8]:
        print(f"  {feat:<22} {imp:.3f}")
