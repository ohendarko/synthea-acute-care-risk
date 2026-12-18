# ADR-0009: CI deploys through GitHub OIDC with a branch-scoped role

- Status: Accepted
- Date: 2026-12-18

## Context
Deploying from a laptop is not repeatable or auditable, and long-lived AWS keys stored as
CI secrets are a common cause of account compromise. The model artifact is gitignored.

## Decision
- GitHub Actions authenticates to AWS with OIDC. The role trusts only this repository's
  main branch and may only assume the CDK bootstrap roles, read stack outputs, and read
  published models under models/ in the data bucket.
- Trained models are published to s3://<data-bucket>/models/<data_hash>/. The deploy
  workflow fetches the model whose data_hash is in the committed reports/metrics.json.
- CI on every push needs no AWS access: it builds the container with a stand-in model and
  smoke-tests it through the Lambda runtime emulator.
- Deploys are manual (workflow_dispatch), API stack only, one at a time.

## Consequences
- No AWS keys exist anywhere in GitHub.
- The deployed model always matches the metrics in the repository at that commit.
- After retraining, run scripts/publish_model.py and commit reports/ before deploying.
- GitHub's OIDC subject carries immutable IDs (repo:owner@id/repo@id:ref:...). The role
  trusts that exact subject, so a recreated repository with the same name is not trusted.
  Found from CloudTrail AssumeRoleWithWebIdentity AccessDenied events.
