"""Validation schema for model_input. Training stops if the data breaks these rules."""

import pandas as pd
import pandera.pandas as pa

SCHEMA = pa.DataFrameSchema(
    {
        "patient_id": pa.Column(str, unique=True),
        "index_date": pa.Column(nullable=False),
        "age_at_index": pa.Column(int, pa.Check.in_range(18, 120)),
        "gender": pa.Column(str, pa.Check.isin(["M", "F"])),
        "prior_ambulatory_2y": pa.Column(int, pa.Check.ge(0)),
        "prior_emergency_2y": pa.Column(int, pa.Check.ge(0)),
        "prior_inpatient_2y": pa.Column(int, pa.Check.ge(0)),
        "prior_urgentcare_2y": pa.Column(int, pa.Check.ge(0)),
        "prior_prediabetes": pa.Column(int, pa.Check.isin([0, 1])),
        "active_conditions_at_index": pa.Column(int, pa.Check.ge(0)),
        "active_medications_at_index": pa.Column(int, pa.Check.ge(0)),
        "hba1c_latest": pa.Column(float, pa.Check.in_range(3, 20), nullable=True),
        "bmi_latest": pa.Column(float, pa.Check.in_range(10, 90), nullable=True),
        "sbp_latest": pa.Column(float, pa.Check.in_range(60, 260), nullable=True),
        "egfr_latest": pa.Column(float, pa.Check.in_range(0, 250), nullable=True),
        "outcome_acute_365d": pa.Column(int, pa.Check.isin([0, 1])),
    },
    checks=[
        pa.Check(lambda df: len(df) >= 1000, error="fewer than 1,000 rows"),
        pa.Check(
            lambda df: 0.01 <= df["outcome_acute_365d"].mean() <= 0.5,
            error="implausible outcome prevalence",
        ),
    ],
    coerce=True,
    strict=False,
)


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Return the validated frame, or raise listing every rule that failed."""
    return SCHEMA.validate(df, lazy=True)
