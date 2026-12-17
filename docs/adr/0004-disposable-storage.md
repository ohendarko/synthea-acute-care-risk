# ADR-0004: Storage is disposable; scripts are the source of truth

- Status: Accepted
- Date: 2026-12-17

## Context
All data in S3 is synthetic and regenerable: scripts/generate_data.sh recreates it exactly
(verified by the reproducibility check), and scripts/upload_raw.sh reloads it.

## Decision
Buckets use RemovalPolicy.DESTROY with auto-delete, so `cdk destroy` removes everything.
Raw files are gzipped CSV under raw/<table>/, one prefix per table, all columns kept.

## Consequences
- Teardown leaves nothing billing; the environment can be rebuilt from the repo.
- This policy would be wrong for real patient data, which needs RETAIN, backups and
  access logging. Revisit if this pipeline ever handles non-synthetic data.
