"""Checks on an uploaded call list before it is scored (kept here so they can be tested)."""

import pandas as pd

from src.config import RAW_INPUTS, TARGET_RAW

MAX_ROWS = 50_000
NUMBER_COLUMNS = ["age", "balance", "campaign", "pdays", "previous"]
YES_NO_COLUMNS = ["default", "housing", "loan"]
REQUIRED = ["age", "job", "balance", "housing", "loan", "campaign", "pdays", "previous"]


def check_batch(batch):
    """Return (problems, warnings). Problems stop the scoring; warnings are shown but scoring goes ahead."""
    problems, warnings = [], []
    if batch.empty:
        return ["The file has no rows."], warnings
    if len(batch) > MAX_ROWS:
        problems.append(f"The file has {len(batch):,} rows; the limit is {MAX_ROWS:,}.")

    missing = [c for c in REQUIRED if c not in batch.columns]
    if missing:
        problems.append("Missing required columns: " + ", ".join(missing)
                        + ". Use the raw UCI column names, as in the sample file.")
        return problems, warnings

    optional_missing = [c for c in RAW_INPUTS if c not in batch.columns and c not in REQUIRED]
    if optional_missing:
        warnings.append("These columns are absent and will be treated as unknown: " + ", ".join(optional_missing) + ".")

    if TARGET_RAW in batch.columns:
        warnings.append(f"The '{TARGET_RAW}' (outcome) column is ignored: the model only uses what is known before the call.")
    ignored = [c for c in ["duration", "day_of_week", "day", "month"] if c in batch.columns]
    if ignored:
        warnings.append("Ignored (not used by the model): " + ", ".join(ignored) + ".")

    for col in NUMBER_COLUMNS:
        if col in batch.columns:
            as_number = pd.to_numeric(batch[col], errors="coerce")
            bad = as_number.isna() & batch[col].notna()
            if bad.all():
                problems.append(f"'{col}' has no readable numbers.")
            elif bad.any():
                warnings.append(f"{bad.sum():,} value(s) in '{col}' are not numbers and are treated as unknown.")

    age = pd.to_numeric(batch["age"], errors="coerce")
    outside = age.notna() & ~age.between(18, 100)
    if outside.any():
        warnings.append(f"{outside.sum():,} age(s) are outside 18 to 100 and are treated as unknown.")

    for col in YES_NO_COLUMNS:
        if col in batch.columns:
            odd = ~batch[col].astype("string").str.strip().str.lower().isin(["yes", "no"]) & batch[col].notna()
            if odd.any():
                warnings.append(f"{odd.sum():,} value(s) in '{col}' are not yes/no and are treated as unknown.")

    campaign = pd.to_numeric(batch["campaign"], errors="coerce")
    if (campaign < 1).any():
        warnings.append("Some 'campaign' values are below 1. It counts calls in this campaign including the next one, so 1 is the lowest.")
    return problems, warnings
