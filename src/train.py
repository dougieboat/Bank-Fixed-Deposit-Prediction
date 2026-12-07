"""Retrain the model chosen in the notebook and save it for the app.

The model, its settings, the imbalance strategy, the calibration and the cut-offs are read
from notebooks/outputs/model_settings.json. The data is split exactly as in the notebook
(grouped and stratified, 20% holdout), so the saved model matches the notebook's.
The app-only extras (dropdown values, a typical client, the app link and the headline
results) are written to model/model_metadata.json, and a sample call list to data/.

Usage, from the repository root:
    python -m src.train
"""

import json

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from src.cleaning import clean_bank_data, profile_groups
from src.config import (APP_URL, DATA_PATH, HOLDOUT_PATH, METADATA_PATH, MODEL_PATH, RANDOM_STATE, RAW_INPUTS,
                        REPO_URL, RESULTS_PATH, SAMPLE_PATH, SETTINGS_PATH, TARGET_RAW, TEST_SIZE)
from src.pipeline import build_estimator

DROPDOWNS = ["job", "marital_status", "education", "credit_default", "housing_loan", "personal_loan",
             "contact_type", "prior_outcome"]


def split(df):
    """Same holdout as the notebook: first fold of a grouped, stratified 5-fold split."""
    X, y = df.drop(columns=TARGET_RAW), df[TARGET_RAW].eq("yes").astype(int)
    splitter = StratifiedGroupKFold(n_splits=round(1 / TEST_SIZE), shuffle=True, random_state=RANDOM_STATE)
    train_idx, test_idx = next(splitter.split(X, y, profile_groups(X)))
    return X.iloc[train_idx], X.iloc[test_idx], y.iloc[train_idx], y.iloc[test_idx]


def app_fields(X_train):
    """Dropdown choices and a typical client (most common value, or median), from the cleaned training data."""
    clean = clean_bank_data(X_train)
    typical = {c: (clean[c].mode().iloc[0] if clean[c].dtype == object else float(clean[c].median()))
               for c in clean.columns}
    typical["days_since_prior"] = None      # the typical client was never contacted before
    return {"input_options": {c: sorted(clean[c].unique().tolist()) for c in DROPDOWNS},
            "typical_client": typical}


def score_table(probabilities, actual):
    """For calling the top 1% to 100% of the holdout list: the lowest chance called, subscribers reached and hit rate."""
    order = np.argsort(-probabilities)
    p, y = probabilities[order], actual[order]
    rows = []
    for share in range(1, 101):
        n = max(1, round(len(p) * share / 100))
        rows.append({"share": share, "cutoff": float(p[n - 1]),
                     "capture": float(y[:n].sum() / y.sum()), "hit_rate": float(y[:n].mean())})
    return rows


def main():
    settings = json.loads(SETTINGS_PATH.read_text())
    results = json.loads(RESULTS_PATH.read_text())

    df = pd.read_csv(DATA_PATH)
    X_train, X_test, y_train, y_test = split(df)

    model = build_estimator(settings).fit(X_train, y_train)
    holdout_p = model.predict_proba(X_test)[:, 1]

    # the notebook saved its own holdout scores: the two models must agree
    notebook = pd.read_csv(HOLDOUT_PATH)
    gap = np.abs(notebook["probability"].to_numpy() - holdout_p).max()
    print(f"Largest gap from the notebook's holdout probabilities: {gap:.2e}")
    if gap > 1e-6:
        raise SystemExit("The retrained model does not match the notebook. Check the settings and the split.")

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH, compress=3)

    metadata = {
        **settings,
        "app_url": APP_URL,
        "repo_url": REPO_URL,
        "train_rows": len(X_train),
        "holdout_rows": len(X_test),
        "train_rate": float(y_train.mean()),
        "holdout": results["holdout"],
        "holdout_operating": results["holdout_operating"],
        "lift_table": results["lift_table"],
        "forecast": results["forecast"],
        "out_of_time": results["out_of_time"],
        "importance": results["importance"],
        "rate_by_year": results["data"]["rate_by_year"],
        "score_table": score_table(holdout_p, y_test.to_numpy()),
        **app_fields(X_train),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2, default=str))

    # a sample call list for the app: 300 holdout clients, raw columns only, no outcome
    sample = X_test[RAW_INPUTS].sample(300, random_state=RANDOM_STATE)
    sample.to_csv(SAMPLE_PATH, index=False)
    print(f"Saved {MODEL_PATH.name}, {METADATA_PATH.name} and {SAMPLE_PATH.name}")


if __name__ == "__main__":
    main()
