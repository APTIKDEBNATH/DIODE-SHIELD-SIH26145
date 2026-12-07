"""
train_models.py
Trains the calibrated Multi-Class HistGradientBoostingClassifier (Tier 2)
and Unsupervised IsolationForest (Tier 3) on the 42 unidirectional features,
evaluating Precision, Recall, FPR, and Precision@K.
"""

import json
import os
import pickle
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.getcwd())
from backend.engine.feature_extractor import FEATURE_NAMES


def train_and_evaluate(
    csv_path: str = "data/synthetic_flows.csv",
    models_dir: str = "data/models",
    seed: int = 42,
) -> dict:
    os.makedirs(models_dir, exist_ok=True)
    df = pd.read_csv(csv_path)

    X = df[FEATURE_NAMES].to_numpy(dtype=np.float64)
    y = df["label"].to_numpy(dtype=int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed
    )

    base_gbdt = HistGradientBoostingClassifier(
        max_depth=6,
        learning_rate=0.08,
        max_iter=200,
        random_state=seed,
    )
    clf = CalibratedClassifierCV(base_gbdt, method="sigmoid", cv=3)
    clf.fit(X_train, y_train)

    # Train IsolationForest strictly on benign baseline traffic
    X_benign_train = X_train[y_train == 0]
    iso = IsolationForest(contamination=0.02, random_state=seed, n_estimators=150)
    iso.fit(X_benign_train)

    probs = clf.predict_proba(X_test)
    preds = np.argmax(probs, axis=1)

    # Binary attack vs benign FPR and Precision@50
    y_bin = (y_test != 0).astype(int)
    p_bin = (preds != 0).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_bin, p_bin).ravel()
    fpr = float(fp / max(1, fp + tn))
    recall = float(tp / max(1, tp + fn))
    precision = float(tp / max(1, tp + fp))

    attack_scores = 1.0 - probs[:, 0]
    top_k_idx = np.argsort(attack_scores)[::-1][:50]
    precision_at_50 = float(np.mean(y_bin[top_k_idx]))

    baseline_mean = np.mean(X_benign_train, axis=0)
    baseline_std = np.std(X_benign_train, axis=0)

    bundle = {
        "classifier": clf,
        "iso_forest": iso,
        "baseline_mean": baseline_mean,
        "baseline_std": baseline_std,
        "feature_names": FEATURE_NAMES,
    }
    bundle_path = os.path.join(models_dir, "diode_hybrid_bundle.pkl")
    with open(bundle_path, "wb") as fh:
        pickle.dump(bundle, fh)

    metrics = {
        "test_samples": int(len(y_test)),
        "binary_precision": round(precision, 4),
        "binary_recall": round(recall, 4),
        "false_positive_rate": round(fpr, 6),
        "precision_at_50": round(precision_at_50, 4),
        "per_class_report": classification_report(y_test, preds, output_dict=True),
    }
    metrics_path = os.path.join(models_dir, "metrics_report.json")
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    print(f"Saved calibrated model bundle -> {bundle_path}")
    print(f"Precision={precision:.4f} | Recall={recall:.4f} | FPR={fpr:.5f} | Precision@50={precision_at_50:.4f}")
    return metrics


if __name__ == "__main__":
    train_and_evaluate()
