"""Train and evaluate the acute-care risk model.

Pre-specified protocol, fixed before any results were seen:
- Stratified 80/20 train/holdout split, seed 42. The holdout is scored exactly once.
- 5-fold stratified CV on the training set compares logistic regression with a
  gradient-boosted tree model. The tree model is chosen only if its mean CV AUROC beats
  logistic regression by more than 0.01; otherwise the simpler model is kept.
- Holdout metrics: AUROC with bootstrap 95% CI, AUPRC (against the prevalence baseline),
  Brier score, and a calibration curve.

Usage: python -m acr.train
"""

import hashlib
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibrationDisplay
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from acr import __version__
from acr.data import load_model_input
from acr.validate import validate

SEED = 42
TREE_MARGIN = 0.01
TARGET = "outcome_acute_365d"
NUMERIC = [
    "age_at_index",
    "prior_ambulatory_2y",
    "prior_emergency_2y",
    "prior_inpatient_2y",
    "prior_urgentcare_2y",
    "prior_prediabetes",
    "active_conditions_at_index",
    "active_medications_at_index",
    "hba1c_latest",
    "bmi_latest",
    "sbp_latest",
    "egfr_latest",
]
CATEGORICAL = ["gender"]
FEATURES = NUMERIC + CATEGORICAL
ARTIFACTS = Path("artifacts")
REPORTS = Path("reports")


def build_pipeline(model) -> Pipeline:
    """Preprocessing lives inside the pipeline, so CV refits it on each training fold only."""
    numeric = Pipeline(
        [
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
        ]
    )
    preprocess = ColumnTransformer(
        [
            ("num", numeric, NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ]
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def candidates() -> dict[str, Pipeline]:
    return {
        "logistic_regression": build_pipeline(LogisticRegression(max_iter=1000)),
        "gradient_boosting": build_pipeline(HistGradientBoostingClassifier(random_state=SEED)),
    }


def cross_validate_models(x: pd.DataFrame, y: pd.Series) -> dict:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    scoring = {"auroc": "roc_auc", "auprc": "average_precision", "brier": "neg_brier_score"}
    results = {}
    for name, pipe in candidates().items():
        s = cross_validate(pipe, x, y, cv=cv, scoring=scoring)
        results[name] = {
            "auroc": summarize(s["test_auroc"]),
            "auprc": summarize(s["test_auprc"]),
            "brier": summarize(-s["test_brier"]),
        }
    return results


def summarize(values: np.ndarray) -> dict:
    return {"mean": round(float(np.mean(values)), 4), "sd": round(float(np.std(values)), 4)}


def choose(cv_results: dict) -> str:
    lr = cv_results["logistic_regression"]["auroc"]["mean"]
    gb = cv_results["gradient_boosting"]["auroc"]["mean"]
    return "gradient_boosting" if gb - lr > TREE_MARGIN else "logistic_regression"


def bootstrap_auroc(y: np.ndarray, p: np.ndarray, n: int = 1000) -> list[float]:
    rng = np.random.default_rng(SEED)
    stats = []
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() != y[idx].max():
            stats.append(roc_auc_score(y[idx], p[idx]))
    return [round(float(v), 4) for v in np.percentile(stats, [2.5, 97.5])]


def data_hash(df: pd.DataFrame) -> str:
    row_hashes = pd.util.hash_pandas_object(df[FEATURES + [TARGET]], index=False)
    return hashlib.sha256(row_hashes.values.tobytes()).hexdigest()[:16]


def save_calibration_plot(y: np.ndarray, p: np.ndarray, name: str) -> None:
    fig, ax = plt.subplots(figsize=(5, 5))
    CalibrationDisplay.from_predictions(y, p, n_bins=10, strategy="quantile", name=name, ax=ax)
    ax.set_title("Holdout calibration")
    fig.tight_layout()
    fig.savefig(REPORTS / "calibration.png", dpi=120)
    plt.close(fig)


def write_model_card(m: dict) -> None:
    h, d = m["holdout"], m["data"]
    lo, hi = h["auroc_ci95"]
    lines = [
        "# Model card: acute-care risk after type 2 diabetes diagnosis",
        "",
        f"- Model: `{m['chosen_model']}` (package version {m['model_version']})",
        "- Intended use: demonstration of a reproducible ML pipeline on synthetic data.",
        "- **Not for clinical use.** Synthea outcomes follow simulator rules.",
        "",
        "## Data",
        f"- {d['rows']:,} adults with new type 2 diabetes (Synthea, full history, ADR-0007).",
        f"- Outcome: emergency or inpatient visit within 365 days; {d['prevalence']:.1%} positive.",
        "- Prediction time: end of the index day (ADR-0006).",
        f"- Data hash: `{d['data_hash']}`",
        "",
        "## Holdout performance (scored once)",
        "| Metric | Value |",
        "| --- | --- |",
        f"| AUROC | {h['auroc']:.3f} (95% CI {lo:.3f} to {hi:.3f}) |",
        f"| AUPRC | {h['auprc']:.3f} (baseline {h['auprc_baseline']:.3f}) |",
        f"| Brier score | {h['brier']:.3f} |",
        f"| Mean predicted vs observed | {h['mean_predicted']:.3f} vs {h['auprc_baseline']:.3f} |",
        "",
        "Calibration: see `reports/calibration.png`.",
        "",
        "## Limitations",
        "- Synthetic, single simulated state (Massachusetts); no external validation.",
        "- Performance reflects how Synthea generates outcomes, not real clinical risk.",
    ]
    (REPORTS / "model_card.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    df = validate(load_model_input()).sort_values("patient_id").reset_index(drop=True)
    x, y = df[FEATURES], df[TARGET].astype(int)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, stratify=y, random_state=SEED
    )

    cv_results = cross_validate_models(x_train, y_train)
    chosen = choose(cv_results)
    model = candidates()[chosen].fit(x_train, y_train)

    y_true = y_test.to_numpy()
    p = model.predict_proba(x_test)[:, 1]
    metrics = {
        "model_version": __version__,
        "data": {
            "rows": len(df),
            "outcomes": int(y.sum()),
            "prevalence": round(float(y.mean()), 4),
            "data_hash": data_hash(df),
        },
        "cv_train": cv_results,
        "chosen_model": chosen,
        "holdout": {
            "rows": len(y_true),
            "outcomes": int(y_true.sum()),
            "auroc": round(float(roc_auc_score(y_true, p)), 4),
            "auroc_ci95": bootstrap_auroc(y_true, p),
            "auprc": round(float(average_precision_score(y_true, p)), 4),
            "auprc_baseline": round(float(y_true.mean()), 4),
            "brier": round(float(brier_score_loss(y_true, p)), 4),
            "mean_predicted": round(float(p.mean()), 4),
        },
    }

    ARTIFACTS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    bundle = {"pipeline": model, "features": FEATURES, "model_version": __version__}
    joblib.dump(bundle, ARTIFACTS / "model.joblib")
    (REPORTS / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    save_calibration_plot(y_true, p, chosen)
    write_model_card(metrics)
    print(
        json.dumps(
            {"cv_train": cv_results, "chosen": chosen, "holdout": metrics["holdout"]}, indent=2
        )
    )


if __name__ == "__main__":
    main()
