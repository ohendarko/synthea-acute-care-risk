import json

import joblib
import pytest
from fastapi.testclient import TestClient
from sklearn.linear_model import LogisticRegression

from acr.api import app as api
from acr.train import FEATURES, TARGET, build_pipeline

VALID = {
    "age_at_index": 55,
    "gender": "F",
    "prior_ambulatory_2y": 4,
    "prior_emergency_2y": 1,
    "prior_inpatient_2y": 0,
    "prior_urgentcare_2y": 1,
    "prior_prediabetes": 1,
    "active_conditions_at_index": 5,
    "active_medications_at_index": 2,
    "hba1c_latest": 7.9,
    "bmi_latest": 31.2,
    "sbp_latest": 138.0,
    "egfr_latest": 82.0,
}


@pytest.fixture
def client(tmp_path, monkeypatch, model_input):
    pipe = build_pipeline(LogisticRegression(max_iter=1000))
    pipe.fit(model_input[FEATURES], model_input[TARGET])
    joblib.dump(
        {"pipeline": pipe, "features": FEATURES, "model_version": "test"},
        tmp_path / "model.joblib",
    )
    metrics = {
        "model_version": "test",
        "chosen_model": "logistic_regression",
        "data": {"data_hash": "abc"},
        "holdout": {"auroc": 0.7},
    }
    (tmp_path / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    monkeypatch.setattr(api, "MODEL_PATH", tmp_path / "model.joblib")
    monkeypatch.setattr(api, "METRICS_PATH", tmp_path / "metrics.json")
    api.load_bundle.cache_clear()
    yield TestClient(api.app)
    api.load_bundle.cache_clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_predict_returns_probability_and_version(client):
    body = client.post("/predict", json=VALID).json()
    assert 0 < body["risk"] < 1
    assert body["model_version"] == "test"


def test_predict_accepts_missing_labs(client):
    payload = VALID | {"hba1c_latest": None, "egfr_latest": None}
    assert client.post("/predict", json=payload).status_code == 200


@pytest.mark.parametrize(
    "bad",
    [
        {"age_at_index": 17},
        {"gender": "X"},
        {"hba1c_latest": 30},
        {"hba1c": 7.0},
    ],
)
def test_invalid_input_is_rejected(client, bad):
    assert client.post("/predict", json=VALID | bad).status_code == 422


def test_model_info_exposes_provenance(client):
    info = client.get("/model-info").json()
    assert info["data_hash"] == "abc"
    assert info["chosen_model"] == "logistic_regression"


def test_home_page_serves_the_calculator(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="risk-form"' in response.text
