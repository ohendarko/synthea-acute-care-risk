# Synthetic Diabetes Acute-Care Risk Pipeline on AWS

![CI](https://github.com/ohendarko/synthea-acute-care-risk/actions/workflows/ci.yml/badge.svg)

**Question:** Among adults newly diagnosed with type 2 diabetes, who will experience an emergency or
inpatient visit within 12 months?

A reproducible, tested pipeline on AWS: synthetic patient records become a SQL cohort on
Athena, a validated scikit-learn model, and a containerized API on Lambda, all deployed with
AWS CDK through GitHub Actions (OIDC, no stored keys).

> Built entirely on synthetic [Synthea](https://github.com/synthetichealth/synthea) data.
> Metrics show the pipeline works, not clinical performance. **Not for clinical use.**

**Try it:** https://xeokunvhyf.execute-api.us-east-2.amazonaws.com opens a risk calculator
(API reference at `/docs`). The first request after a quiet period takes about 13 seconds.

## At a glance

| | |
| --- | --- |
| Data | 57,482 synthetic patients with full medical history; 113 million observations |
| Cohort | 4,055 adults with new type 2 diabetes; 655 (16.2%) had the outcome |
| Model | Logistic regression, chosen over gradient boosting by a pre-specified rule |
| Holdout | AUROC 0.680 (95% CI 0.629 to 0.730); AUPRC 0.339 vs a 0.162 baseline |
| Tests | 27 unit tests (no AWS) and 9 integration tests on real Athena |
| Infrastructure | 3 CDK stacks: storage, API, CI identity |

## Architecture

```mermaid
flowchart LR
    subgraph Data
        A[Synthea CSVs] --> B[S3 raw, gzip]
        B --> C[Athena raw tables]
        C --> D[S3 curated, Parquet]
        D --> E[Cohort and feature SQL]
        E --> F[model_input]
    end
    subgraph Model
        F --> G[Validate and train]
        G --> H[S3 models by data hash]
    end
    subgraph Serving
        H --> I[Docker image in ECR]
        I --> J[AWS Lambda]
        K[API Gateway, throttled] --> J
    end
    L[GitHub Actions: CI and OIDC deploy] -.-> I
```

| Layer | What it does | Where |
| --- | --- | --- |
| Data generation | Seeded, reproducible Synthea run with full history | `scripts/generate_data.sh` |
| Raw | Gzipped CSVs in S3, described to Glue as all-string tables | `sql/ddl/` |
| Curated | Parquet, typed, only the columns the model needs; row counts reconciled | `sql/curated/` |
| Cohort and features | Index date, eligibility flags, outcome, leakage-safe features | `sql/cohort/` |
| Model | pandera validation, pre-specified CV protocol, single holdout | `src/acr/train.py` |
| API | FastAPI + Mangum on Lambda, pinned to the training environment | `src/acr/api/`, `Dockerfile` |
| Infrastructure | S3, Glue, Athena workgroup with a 10 GB per-query cap, Lambda, HTTP API, alarms, OIDC role | `infra/` |

## Results

### Cohort funnel

| Step | Patients |
| --- | --- |
| First type 2 diabetes diagnosis | 4,236 |
| Excluding cystic-fibrosis-related diabetes | 4,221 |
| Adult at diagnosis | 4,221 |
| At least 2 years of prior history | 4,221 |
| 365 days of follow-up | **4,055** |

### Model

Protocol, fixed before results were seen: stratified 80/20 split; 5-fold CV on the training
set; gradient boosting chosen only if its CV AUROC beats logistic regression by more than
0.01; the holdout is scored once.

| 5-fold CV (training set) | Logistic regression | Gradient boosting |
| --- | --- | --- |
| AUROC | **0.641 ± 0.024** | 0.611 ± 0.025 |
| AUPRC | **0.317 ± 0.039** | 0.273 ± 0.037 |
| Brier score | **0.127** | 0.138 |

| Holdout (811 patients, 131 outcomes) | Value |
| --- | --- |
| AUROC | 0.680 (95% bootstrap CI 0.629 to 0.730) |
| AUPRC | 0.339 (prevalence baseline 0.162) |
| Brier score | 0.126 (0.135 for predicting the base rate) |
| Mean predicted vs observed risk | 0.166 vs 0.162 |

![Holdout calibration](reports/calibration.png)

Discrimination is modest and calibration is close to the diagonal. Details in the
[model card](reports/model_card.md).

### A data-quality finding

Synthea exports only the last 10 years of detailed records by default. That made lab
missingness and the outcome rate depend on the decade of diagnosis, a pattern a model
would have learned as "recent diagnosis means high risk". Regenerating with full history
removed it ([ADR-0007](docs/adr/0007-full-export-history.md)).

| | 10-year export | Full history |
| --- | --- | --- |
| Encounters, 2016 to 2017 | 82k to 213k (cliff) | 210k to 213k (smooth) |
| HbA1c missing | 69.5% | 6.0% |
| Outcome rate, 2000s vs 2020s | 4.1% vs 16.6% | 16.2% vs 16.6% |
| Outcome events | 302 | 655 |

### Cost optimization

Counting HbA1c results scans <raw MB> MB on raw gzipped CSV and <curated MB> MB on curated
Parquet, for the same answer. Every query runs in a workgroup capped at 10 GB scanned.

## Reproduce from scratch

Prerequisites: an AWS account, AWS CLI 2.32+, Python 3.12, Node.js 22, Java 17+, Docker,
and about 25 GB of free disk. Commands are bash (Git Bash on Windows).

```bash
# 1. Environment
aws login --profile acr && export AWS_PROFILE=acr
python -m venv .venv && source .venv/Scripts/activate   # bin/activate on macOS/Linux
pip install -c requirements-dev.lock -e ".[dev,infra,train,api]"
npm install -g aws-cdk

# 2. Storage
cdk bootstrap "aws://$(aws sts get-caller-identity --query Account --output text)/us-east-2"
(cd infra && cdk deploy AcrStorage)

# 3. Data (Synthea jar SHA-256: <jar sha256>)
./scripts/generate_data.sh
./scripts/upload_raw.sh

# 4. Tables
python scripts/run_sql.py sql/ddl/*.sql
python scripts/build_tables.py curated
python scripts/build_tables.py derived

# 5. Model
python -m acr.train
python scripts/publish_model.py

# 6. API
(cd infra && cdk deploy AcrApi -c alarm_email=you@example.com)
```

Verify with `python scripts/run_sql.py sql/checks/*.sql` and `pytest -m integration`.

## Testing

```bash
pytest                   # 27 unit tests, no AWS
pytest -m integration    # 9 tests on real Athena
```

The integration suite builds an isolated copy of every table from nine hand-built patients
with known answers: a minor, a death within the year, missing history, cystic-fibrosis-related
diabetes, an emergency visit on the index day, and outcome visits on day 365 and day 366.
It then checks the eligibility flags, the outcome window edges and the prediction-time cut-off,
and drops everything.

## API

| Method | Path | Returns |
| --- | --- | --- |
| GET | `/health` | `{"status": "ok"}` |
| GET | `/model-info` | Model version, data hash, holdout metrics |
| POST | `/predict` | Risk (0 to 1) for one patient's features at diagnosis; labs may be null |

```bash
curl -X POST "$API/predict" -H "Content-Type: application/json" -d @tests/events/predict_body.json
```

Throttled to 2 requests per second with a burst of 5. Warm predictions take 2 to 20 ms;
the model uses 265 of 1,024 MB of memory.

## Decisions

| ADR | Decision |
| --- | --- |
| [0001](docs/adr/0001-account-and-region.md) | Free-plan project account in us-east-2 |
| [0002](docs/adr/0002-python-version.md) | Python 3.12 across local, container and CI |
| [0003](docs/adr/0003-population-size.md) | Generate 50,000 patients |
| [0004](docs/adr/0004-disposable-storage.md) | Storage is disposable; scripts are the source of truth |
| [0005](docs/adr/0005-workgroup-client-settings.md) | Athena workgroup does not override client settings |
| [0006](docs/adr/0006-prediction-time.md) | Prediction time is the end of the index day |
| [0007](docs/adr/0007-full-export-history.md) | Export full patient history from Synthea |
| [0008](docs/adr/0008-public-throttled-api.md) | Public API protected by throttling |
| [0009](docs/adr/0009-ci-oidc-deploy.md) | CI deploys through GitHub OIDC, no stored keys |

## Cost

Spend for the build month: <total> before credits, covered by Free Tier credits. An idle
deployment costs cents per month: S3 storage and ECR images. Lambda, API Gateway and
Athena charge only when used.

## Limitations

- Synthetic data from one simulated US state; outcomes follow Synthea's rules, so the
  metrics do not describe real clinical risk.
- No external validation, and no assessment of performance across subgroups.
- The public API has no authentication. A real deployment would need authentication,
  audit logging and a privacy review before handling any real data.

## Teardown

```bash
cd infra && cdk destroy AcrApi AcrCi AcrStorage
```

This removes everything except the `CDKToolkit` bootstrap stack, which you can delete in
the CloudFormation console. Old container images build up in the CDK assets ECR repository
with each deploy; delete them in the ECR console if you keep the project running.
