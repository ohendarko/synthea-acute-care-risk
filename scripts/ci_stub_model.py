"""Write a stand-in model so CI can build and smoke-test the container without AWS.

Trained on the generated data from tests/conftest.py. Never deployed: deploys use the S3 model.
Usage (repo root): PYTHONPATH=. python scripts/ci_stub_model.py
"""

from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression
from tests.conftest import make_model_input

from acr.train import FEATURES, TARGET, build_pipeline


def main() -> None:
    df = make_model_input()
    pipe = build_pipeline(LogisticRegression(max_iter=1000)).fit(df[FEATURES], df[TARGET])
    Path("artifacts").mkdir(exist_ok=True)
    bundle = {"pipeline": pipe, "features": FEATURES, "model_version": "ci-stub"}
    joblib.dump(bundle, "artifacts/model.joblib")
    print("wrote artifacts/model.joblib (CI stub)")


if __name__ == "__main__":
    main()
