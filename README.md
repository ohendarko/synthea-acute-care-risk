# Synthetic Diabetes Acute-Care Risk Pipeline on AWS

**Question:** Among adults newly diagnosed with diabetes, who has an emergency or inpatient
visit within 12 months?

A reproducible pipeline that turns synthetic patient records into a deployed risk model:
SQL cohort building on Athena, a validated scikit-learn model, and a containerized API on
AWS Lambda, all deployed with AWS CDK.

> Built entirely on synthetic [Synthea](https://github.com/synthetichealth/synthea) data.
> Metrics show the pipeline works, not clinical performance. Not for clinical use.

## Architecture

```mermaid
flowchart LR
    A[Synthea CSVs] --> B[S3 raw]
    B --> C[Athena + Glue DDL]
    C --> D[S3 curated Parquet]
    D --> E[Cohort SQL: model_input]
    E --> F[Validate and train]
    F --> G[Docker image in ECR]
    G --> H[AWS Lambda]
    I[API Gateway] --> H
```

## Roadmap

- [x] Stage 0: Account guardrails
- [x] Stage 1: Repo skeleton, linting, tests, pre-commit
- [x] Stage 2: Synthetic data
- [x] Stage 3: Storage and catalog (CDK)
- [x] Stage 4: SQL layer
- [x] Stage 5: Validation and training
- [x] Stage 6: Tests
- [x] Stage 7: API and container
- [x] Stage 8: Deployment
- [x] Stage 9: CI/CD
- [ ] Stage 10: Documentation

## Repository layout

| Path | Contents |
| --- | --- |
| `infra/` | AWS CDK app |
| `sql/` | DDL, curated tables, cohort and feature queries |
| `src/acr/` | Data access, validation, training and API code |
| `tests/` | Unit tests and opt-in integration tests |
| `docs/` | Decision records and data dictionary |

## Data

Generated with [Synthea](https://github.com/synthetichealth/synthea) by `scripts/generate_data.sh`:
50,000 living patients, seed 42, clinician seed 42, reference date 2026-12-01, Massachusetts.
Raw data is not committed; rerun the script to reproduce it.

- Synthea jar SHA-256: `<hash from 2.10>`
- Reproducibility check: two runs with identical inputs give identical patients, conditions and encounters.

| Table | Rows |
| --- | --- |
| patients | 57,482 |
| encounters | 9372370 |
| conditions | 5611597 |
| medications | 5464206 |
| observations | 113221550 |

Preview cohort (`scripts/profile_data.py`): 4,047 adults with new type 2 diabetes and 365 days of
follow-up; 302 (7.5%) had an emergency or inpatient visit within 365 days. Final definitions live in `sql/`.
Parquet conversion: counting HbA1c results scans 473.0 MB on raw gzipped CSV vs 29.3 MB on curated Parquet (~16x less).

## Development

```bash
py -3.12 -m venv .venv && source .venv/Scripts/activate
pip install -e ".[dev]"
pre-commit install
ruff check . && pytest
```

## Decisions

See [`docs/adr/`](docs/adr/).

## Results, cost and limitations

Added as stages complete.

## Testing

```bash
pytest                      # unit tests, no AWS (about 17 tests)
pytest -m integration       # real Athena: warehouse checks + cohort SQL on hand-built patients
```

## API

| Method | Path | Returns |
| --- | --- | --- |
| GET | `/health` | `{"status": "ok"}` |
| GET | `/model-info` | Model version, data hash, holdout metrics |
| POST | `/predict` | Risk (0–1) for one patient's features at diagnosis; labs may be null |

Run locally: `uvicorn acr.api.app:app --port 8000`, then open http://localhost:8000/docs.
Container: `docker build --platform linux/amd64 -t acr-api:local .` (see `tests/events/` for Lambda test events).
Live: https://xeokunvhyf.execute-api.us-east-2.amazonaws.com (opens the interactive docs).
Throttled to 2 requests/second with a burst of 5 (excess requests get HTTP 429). Synthetic data only.
Cold start (first request after idle): ~13 s, dominated by loading scikit-learn and pandas.
Warm predictions: 2–20 ms. Memory used: 265 of 1,024 MB.

![CI](https://github.com/ohendarko/synthea-acute-care-risk/actions/workflows/ci.yml/badge.svg)
