# ADR-0003: Generate 50,000 patients

- Status: Accepted
- Date: 2026-12-16

## Context
A 10,000-patient run gave a preview cohort of 822 with 62 outcome events (7.5%).
That leaves about 12 positives in a 20% holdout and roughly 4 events per feature,
too few for stable estimates.

## Decision
Generate 50,000 living patients (57,482 including deceased), same seeds and reference date.
The preview cohort is 4,047 with 302 outcome events (7.5%).

## Consequences
- About 20 events per feature and about 60 positives in the holdout.
- Raw CSVs are 9.3 GB, so they are gzipped before upload and converted to Parquet in Athena.
