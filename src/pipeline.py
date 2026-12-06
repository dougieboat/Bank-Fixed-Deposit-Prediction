"""Builds the same pipeline as the notebook: clean -> prepare -> (rebalance) -> model -> (calibration)."""

from catboost import CatBoostClassifier
from imblearn.combine import SMOTEENN
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline as SkPipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, PowerTransformer, StandardScaler
from xgboost import XGBClassifier

from src.cleaning import clean_bank_data
from src.config import CATEGORICAL, NUMERIC, RANDOM_STATE


def base_model(name):
    """The model with the same default settings used in the notebook's comparison."""
    models = {
        "Logistic Regression": LogisticRegression(max_iter=2000),
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1,
                                                random_state=RANDOM_STATE),
        "HistGradientBoosting": HistGradientBoostingClassifier(random_state=RANDOM_STATE),
        "XGBoost": XGBClassifier(n_estimators=300, learning_rate=0.05, max_depth=5, n_jobs=-1,
                                 random_state=RANDOM_STATE, verbosity=0),
        "LightGBM": LGBMClassifier(n_estimators=300, learning_rate=0.05, verbose=-1, random_state=RANDOM_STATE),
        "CatBoost": CatBoostClassifier(iterations=300, verbose=0, random_state=RANDOM_STATE,
                                       allow_writing_files=False),
    }
    return models[name]


def resampler(strategy):
    if strategy == "SMOTE":
        return SMOTE(random_state=RANDOM_STATE)
    if strategy == "SMOTEENN":
        return SMOTEENN(random_state=RANDOM_STATE)
    return None


def build_pipeline(model, rebalance=None, power=False):
    """Clean -> prepare -> (rebalance) -> model, as one imblearn Pipeline."""
    numeric_steps = [("fill", SimpleImputer(strategy="median"))]
    if power:
        numeric_steps.append(("yeo_johnson", PowerTransformer(method="yeo-johnson")))
    else:
        numeric_steps.append(("scale", StandardScaler()))

    prepare = ColumnTransformer([
        ("numbers", SkPipeline(numeric_steps), NUMERIC),
        ("categories", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20, sparse_output=False),
         CATEGORICAL),
    ])
    steps = [("clean", FunctionTransformer(clean_bank_data)), ("prepare", prepare)]
    if rebalance is not None:
        steps.append(("rebalance", rebalance))
    steps.append(("model", model))
    return Pipeline(steps)


def build_estimator(settings):
    """The final model described by notebooks/outputs/model_settings.json (unfitted)."""
    model = base_model(settings["model"]).set_params(**settings["params"])
    if settings["strategy"] == "class weights":
        model.set_params(**settings["class_weight_params"])
    pipeline = build_pipeline(model, resampler(settings["strategy"]))
    if settings["calibration"] == "uncalibrated":
        return pipeline
    inner_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    return CalibratedClassifierCV(pipeline, method=settings["calibration"], cv=inner_cv)
