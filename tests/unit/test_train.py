import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from acr.train import FEATURES, TARGET, bootstrap_auroc, build_pipeline, choose, data_hash


def fitted(model_input):
    pipe = build_pipeline(LogisticRegression(max_iter=1000))
    return pipe.fit(model_input[FEATURES], model_input[TARGET])


def test_pipeline_handles_missing_values_and_returns_probabilities(model_input):
    p = fitted(model_input).predict_proba(model_input[FEATURES])[:, 1]
    assert p.shape == (len(model_input),)
    assert np.all((p >= 0) & (p <= 1))


def test_missing_value_indicators_are_added(model_input):
    names = fitted(model_input).named_steps["preprocess"].get_feature_names_out()
    assert any("missingindicator_hba1c_latest" in n for n in names)


@pytest.mark.parametrize(
    ("lr", "gb", "expected"),
    [
        (0.70, 0.72, "gradient_boosting"),
        (0.70, 0.705, "logistic_regression"),
        (0.70, 0.65, "logistic_regression"),
    ],
)
def test_tree_model_must_beat_logistic_regression_by_margin(lr, gb, expected):
    results = {
        "logistic_regression": {"auroc": {"mean": lr}},
        "gradient_boosting": {"auroc": {"mean": gb}},
    }
    assert choose(results) == expected


def test_bootstrap_interval_brackets_point_estimate():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 400)
    p = np.clip(y * 0.3 + rng.random(400) * 0.7, 0, 1)
    lo, hi = bootstrap_auroc(y, p, n=200)
    assert 0 <= lo <= roc_auc_score(y, p) <= hi <= 1


def test_data_hash_is_stable_and_detects_changes(model_input):
    original = data_hash(model_input)
    assert data_hash(model_input.copy()) == original
    changed = model_input.copy()
    changed.loc[0, "age_at_index"] += 1
    assert data_hash(changed) != original
