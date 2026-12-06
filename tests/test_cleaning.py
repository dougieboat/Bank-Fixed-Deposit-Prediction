import numpy as np
import pandas as pd
import pytest

from src.batch_checks import check_batch
from src.cleaning import clean_bank_data, profile_groups
from src.config import CATEGORICAL, DATA_PATH, MODEL_INPUTS, RAW_INPUTS


@pytest.fixture(scope="module")
def raw():
    return pd.read_csv(DATA_PATH)


def one_client(**changes):
    row = {"age": 40, "job": "admin.", "marital": "married", "education": "secondary", "default": "no",
           "balance": 500, "housing": "yes", "loan": "no", "contact": "cellular", "campaign": 2,
           "pdays": -1, "previous": 0, "poutcome": None}
    row.update(changes)
    return pd.DataFrame([row])


def test_output_columns_and_no_text_gaps(raw):
    clean = clean_bank_data(raw.drop(columns="y"))
    assert list(clean.columns) == MODEL_INPUTS
    assert len(clean) == len(raw)
    assert clean[CATEGORICAL].isna().sum().sum() == 0


def test_never_contacted_code_becomes_blank():
    clean = clean_bank_data(one_client())
    assert np.isnan(clean.loc[0, "days_since_prior"])
    assert clean.loc[0, "contacted_before"] == "no"
    assert clean.loc[0, "prior_outcome"] == "not contacted"


def test_contacted_client_keeps_days_and_outcome():
    clean = clean_bank_data(one_client(pdays=90, previous=2, poutcome="success"))
    assert clean.loc[0, "days_since_prior"] == 90
    assert clean.loc[0, "contacted_before"] == "yes"
    assert clean.loc[0, "prior_outcome"] == "success"


def test_contacted_client_with_blank_outcome_is_unknown():
    clean = clean_bank_data(one_client(pdays=90, previous=2, poutcome=None))
    assert clean.loc[0, "prior_outcome"] == "unknown"


def test_impossible_values_are_blanked():
    clean = clean_bank_data(one_client(age=150, previous=275, pdays=10))
    assert np.isnan(clean.loc[0, "age"])
    assert np.isnan(clean.loc[0, "prior_contacts"])


def test_text_is_tidied():
    clean = clean_bank_data(one_client(job="  ADMIN. ", marital="Married ", contact=None))
    assert clean.loc[0, "job"] == "admin"
    assert clean.loc[0, "marital_status"] == "married"
    assert clean.loc[0, "contact_type"] == "not recorded"


def test_cleaning_is_stateless(raw):
    """A row is cleaned the same way on its own as inside the full file."""
    X = raw.drop(columns="y")
    full = clean_bank_data(X)
    for i in [0, 40_658, 45_210]:
        alone = clean_bank_data(X.iloc[[i]])
        pd.testing.assert_frame_equal(alone, full.iloc[[i]])


def test_missing_optional_columns_still_clean():
    clean = clean_bank_data(one_client().drop(columns=["education", "contact", "poutcome"]))
    assert clean.loc[0, "education"] == "unknown"
    assert clean.loc[0, "contact_type"] == "not recorded"


def test_twins_get_the_same_group():
    rows = pd.concat([one_client(), one_client(), one_client(age=41)], ignore_index=True)
    groups = profile_groups(rows)
    assert groups[0] == groups[1] != groups[2]


def test_batch_checks_pass_on_clean_data(raw):
    problems, warnings = check_batch(raw[RAW_INPUTS].head(50))
    assert problems == [] and warnings == []


def test_batch_checks_catch_bad_files(raw):
    problems, _ = check_batch(raw[RAW_INPUTS].drop(columns=["age", "balance"]).head(5))
    assert any("Missing required columns" in p for p in problems)

    problems, _ = check_batch(pd.DataFrame(columns=RAW_INPUTS))
    assert problems == ["The file has no rows."]

    bad = raw[RAW_INPUTS + ["y", "duration"]].head(5).astype(object)
    bad.loc[bad.index[0], "age"] = "forty"
    bad.loc[bad.index[1], "age"] = 7
    bad.loc[bad.index[2], "housing"] = "maybe"
    problems, warnings = check_batch(bad)
    assert problems == []
    text = " ".join(warnings)
    for expected in ["'y' (outcome) column is ignored", "duration", "not numbers", "outside 18 to 100", "not yes/no"]:
        assert expected in text
