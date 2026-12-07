"""Shared settings for the cleaning, the training script and the app (same values as the notebook)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REPO_URL = "https://github.com/dougieboat/Bank-Fixed-Deposit-Prediction"
APP_URL = "https://bank-fixed-deposit-predictor.streamlit.app"
DATA_PATH = ROOT / "data" / "bank_marketing.csv"
DATA_URL = "https://raw.githubusercontent.com/dougieboat/Bank-Fixed-Deposit-Prediction/main/data/bank_marketing.csv"
SETTINGS_PATH = ROOT / "notebooks" / "outputs" / "model_settings.json"
RESULTS_PATH = ROOT / "notebooks" / "outputs" / "results.json"
HOLDOUT_PATH = ROOT / "notebooks" / "outputs" / "holdout_scores.csv"
MODEL_PATH = ROOT / "model" / "bank_fixed_deposit_model.joblib"
METADATA_PATH = ROOT / "model" / "model_metadata.json"
SAMPLE_PATH = ROOT / "data" / "sample_call_list.csv"

TARGET_RAW = "y"
TARGET = "subscribed"
RANDOM_STATE = 42
TEST_SIZE = 0.20
N_FOLDS = 5

# raw UCI name -> clean name
COLUMN_NAMES = {
    "age": "age",
    "job": "job",
    "marital": "marital_status",
    "education": "education",
    "default": "credit_default",
    "balance": "balance",
    "housing": "housing_loan",
    "loan": "personal_loan",
    "contact": "contact_type",
    "day_of_week": "day_of_month",   # the UCI name is wrong: values are 1 to 31
    "month": "month",
    "duration": "call_duration",
    "campaign": "campaign_contacts",
    "pdays": "days_since_prior",
    "previous": "prior_contacts",
    "poutcome": "prior_outcome",
    "y": "subscribed",
}

TEXT_COLUMNS = ["job", "marital_status", "education", "credit_default", "housing_loan",
                "personal_loan", "contact_type", "month", "prior_outcome"]
NUMERIC = ["age", "balance", "campaign_contacts", "prior_contacts", "days_since_prior"]
CATEGORICAL = ["job", "marital_status", "education", "credit_default", "housing_loan", "personal_loan",
               "contact_type", "prior_outcome", "contacted_before"]
MODEL_INPUTS = NUMERIC + CATEGORICAL

# the raw columns a call list must have (call length, day and month are not used)
RAW_INPUTS = ["age", "job", "marital", "education", "default", "balance", "housing", "loan",
              "contact", "campaign", "pdays", "previous", "poutcome"]

NEVER_CONTACTED_CODE = -1
MAX_PRIOR_CONTACTS = 100
AGE_RANGE = (18, 100)
