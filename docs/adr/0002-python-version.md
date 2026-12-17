# ADR-0002: Pin Python 3.12 across local, container and CI

- Status: Accepted
- Date: 2026-12-16

## Context
The model is trained locally and served from a Lambda container. Pickled scikit-learn
artifacts are not reliably portable across Python or library versions.

## Decision
Use Python 3.12 everywhere: the local virtual environment, the Lambda base image
(python:3.12), and the GitHub Actions runner. `requires-python` enforces it.

## Consequences
- Training and serving load the same artifact without version drift.
- Moving to a newer Python means changing all three places together, in one commit.
