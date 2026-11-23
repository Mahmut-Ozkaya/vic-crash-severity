"""Model definitions. Each factory returns an unfitted scikit-learn Pipeline,
so preprocessing is fitted on training data only (no leakage from valid/test).

- baseline_prior: always predicts the training base rate. Any real model must beat this.
- logistic_regression: interpretable linear baseline (one-hot + scaling).
- gradient_boosting: HistGradientBoosting with native categorical support;
  usually the strongest on tabular data like this.
"""

from __future__ import annotations

from collections.abc import Callable

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from crashrisk import config

Cols = dict[str, list[str]]


def make_baseline(cols: Cols, quick: bool = False) -> Pipeline:
    return Pipeline([("clf", DummyClassifier(strategy="prior"))])


def make_logistic(cols: Cols, quick: bool = False) -> Pipeline:
    pre = ColumnTransformer(
        [
            (
                "num",
                Pipeline(
                    [
                        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                        ("scale", StandardScaler()),
                    ]
                ),
                cols["numeric"],
            ),
            ("bin", "passthrough", cols["binary"]),
            # Rare categories (< 20 rows) are grouped so they don't get noisy coefficients.
            (
                "cat",
                OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20),
                cols["categorical"],
            ),
        ]
    )
    return Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=300 if quick else 2000))])


def make_gradient_boosting(cols: Cols, quick: bool = False) -> Pipeline:
    cat, rest = cols["categorical"], cols["numeric"] + cols["binary"]
    pre = ColumnTransformer(
        [
            # Unseen or missing categories -> negative codes, which HGB treats as missing.
            (
                "cat",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-2
                ),
                cat,
            ),
            ("rest", "passthrough", rest),  # HGB handles NaN in numeric columns natively
        ]
    )
    clf = HistGradientBoostingClassifier(
        learning_rate=0.05,
        max_iter=50 if quick else 600,
        max_leaf_nodes=31,
        min_samples_leaf=50,
        l2_regularization=1.0,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=30,
        categorical_features=[True] * len(cat) + [False] * len(rest),
        random_state=config.RANDOM_STATE,
    )
    return Pipeline([("pre", pre), ("clf", clf)])


MODELS: dict[str, Callable[..., Pipeline]] = {
    "baseline_prior": make_baseline,
    "logistic_regression": make_logistic,
    "gradient_boosting": make_gradient_boosting,
}
