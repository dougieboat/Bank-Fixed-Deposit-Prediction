"""The cleaning rules from the notebook, as one function the pipeline can repeat on any call list."""

import numpy as np
import pandas as pd

from src.config import (AGE_RANGE, CATEGORICAL, COLUMN_NAMES, MAX_PRIOR_CONTACTS, MODEL_INPUTS,
                        NEVER_CONTACTED_CODE, NUMERIC, TEXT_COLUMNS)


def clean_bank_data(raw):
    """Apply the cleaning, gap labels and new columns to raw UCI columns; return the model inputs."""
    data = raw.rename(columns=COLUMN_NAMES)
    # any input column absent from the file (possible in uploads) is added as blank
    data = data.assign(**{c: np.nan for c in NUMERIC + TEXT_COLUMNS if c not in data})

    # text columns: trim, lower case, 'admin.' -> 'admin'
    data[TEXT_COLUMNS] = data[TEXT_COLUMNS].apply(lambda col: col.astype("string").str.strip().str.lower())
    data["job"] = data["job"].replace({"admin.": "admin"})

    # numbers (as decimals, so one row and a whole file give the same types); the -1 code,
    # the unbelievable contact count and out-of-range ages become blanks
    data[NUMERIC] = data[NUMERIC].apply(pd.to_numeric, errors="coerce").astype(float)
    data["days_since_prior"] = data["days_since_prior"].mask(data["days_since_prior"].eq(NEVER_CONTACTED_CODE))
    data["prior_contacts"] = data["prior_contacts"].mask(data["prior_contacts"] > MAX_PRIOR_CONTACTS)
    data["age"] = data["age"].where(data["age"].between(*AGE_RANGE))

    # labels for the text gaps
    data["job"] = data["job"].fillna("unknown")
    data["education"] = data["education"].fillna("unknown")
    data["contact_type"] = data["contact_type"].fillna("not recorded")
    data["prior_outcome"] = np.where(data["prior_contacts"].eq(0), "not contacted",
                                     data["prior_outcome"].fillna("unknown"))

    # new column
    data["contacted_before"] = np.where(data["prior_contacts"].eq(0), "no", "yes")

    # plain text for the encoder; any other blank text (possible in uploaded files) becomes 'unknown'
    data[CATEGORICAL] = data[CATEGORICAL].astype(object).fillna("unknown")
    return data[MODEL_INPUTS]


def profile_groups(raw):
    """Fingerprint of each client's model inputs, so identical profiles stay on one side of a split."""
    return pd.util.hash_pandas_object(clean_bank_data(raw), index=False)
