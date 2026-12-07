import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.config import HOLDOUT_PATH, METADATA_PATH, MODEL_PATH, RAW_INPUTS, SAMPLE_PATH

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


@pytest.fixture(scope="module")
def model():
    return joblib.load(MODEL_PATH)


def test_saved_model_matches_notebook_holdout_scores(model):
    holdout = pd.read_csv(HOLDOUT_PATH)
    p = model.predict_proba(holdout[RAW_INPUTS])[:, 1]
    assert np.allclose(p, holdout["probability"], atol=1e-6)


def test_unseen_categories_do_not_break_the_model(model):
    row = pd.read_csv(SAMPLE_PATH).head(1).copy()
    row["job"] = "astronaut"
    row["contact"] = "carrier pigeon"
    p = model.predict_proba(row)[:, 1]
    assert 0 <= p[0] <= 1


def test_probabilities_are_sensible(model):
    p = model.predict_proba(pd.read_csv(SAMPLE_PATH))[:, 1]
    assert ((p >= 0) & (p <= 1)).all()
    assert 0.05 < p.mean() < 0.25


def test_metadata_has_app_fields():
    meta = json.loads(METADATA_PATH.read_text())
    for key in ["app_url", "input_options", "typical_client", "cutoffs", "holdout", "lift_table", "score_table"]:
        assert key in meta


def test_app_runs_and_scores_a_client():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert at.session_state["last_chance"] is None   # nothing is shown until the button is pressed
    check = [b for b in at.button if b.label == "Check this client"][0]
    check.click().run()
    first = at.session_state["last_chance"]
    assert 0 < first < 1
    at.number_input[0].set_value(65).run()           # a change hides the old result
    assert at.session_state["last_chance"] is None
    [b for b in at.button if b.label == "Check this client"][0].click().run()
    assert not at.exception
    assert 0 < at.session_state["last_chance"] < 1 and at.session_state["last_chance"] != first


def test_app_scores_the_sample_list():
    at = AppTest.from_file(APP, default_timeout=120).run()
    sample_button = [b for b in at.button if "sample" in b.label.lower()][0]
    sample_button.click().run()
    assert not at.exception
    assert at.session_state["scored_rows"] == 300


def test_contacted_before_shows_extra_fields():
    at = AppTest.from_file(APP, default_timeout=120).run()
    before = len(at.number_input)
    at.checkbox[0].check().run()
    assert len(at.number_input) == before + 2


def test_every_calling_rule_works():
    at = AppTest.from_file(APP, default_timeout=120).run()
    for option in at.sidebar.radio[0].options:
        at.sidebar.radio[0].set_value(option).run()
        assert not at.exception
