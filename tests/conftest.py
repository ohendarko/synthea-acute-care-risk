"""Shared test fixtures."""

import numpy as np
import pandas as pd
import pytest


def make_model_input(n: int = 1200, seed: int = 0) -> pd.DataFrame:
    """A synthetic model_input frame with the production columns and plausible values."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "patient_id": [f"p{i:05d}" for i in range(n)],
            "index_date": pd.Timestamp("2020-06-01"),
            "age_at_index": rng.integers(18, 90, n),
            "gender": rng.choice(["M", "F"], n),
            "prior_ambulatory_2y": rng.poisson(3, n),
            "prior_emergency_2y": rng.poisson(0.3, n),
            "prior_inpatient_2y": rng.poisson(0.1, n),
            "prior_urgentcare_2y": rng.poisson(0.5, n),
            "prior_prediabetes": rng.integers(0, 2, n),
            "active_conditions_at_index": rng.poisson(4, n),
            "active_medications_at_index": rng.poisson(2, n),
            "hba1c_latest": rng.normal(7.5, 1.0, n).clip(4, 14),
            "bmi_latest": rng.normal(30, 5, n).clip(15, 60),
            "sbp_latest": rng.normal(130, 15, n).clip(90, 200),
            "egfr_latest": rng.normal(80, 20, n).clip(10, 150),
        }
    )
    for col in ["hba1c_latest", "bmi_latest", "egfr_latest"]:
        df.loc[rng.random(n) < 0.1, col] = np.nan
    logit = -2 + 0.4 * df["prior_emergency_2y"] + 0.02 * (df["age_at_index"] - 50)
    df["outcome_acute_365d"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return df


@pytest.fixture
def model_input() -> pd.DataFrame:
    return make_model_input()
