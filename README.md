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
- [ ] Stage 2: Synthetic data
- [ ] Stage 3: Storage and catalog (CDK)
- [ ] Stage 4: SQL layer
- [ ] Stage 5: Validation and training
- [ ] Stage 6: Tests
- [ ] Stage 7: API and container
- [ ] Stage 8: Deployment
- [ ] Stage 9: CI/CD
- [ ] Stage 10: Documentation

## Repository layout

| Path | Contents |
| --- | --- |
| `infra/` | AWS CDK app |
| `sql/` | DDL, curated tables, cohort and feature queries |
| `src/acr/` | Data access, validation, training and API code |
| `tests/` | Unit tests and opt-in integration tests |
| `docs/` | Decision records and data dictionary |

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
