# ADR-0007: Export full patient history from Synthea

- Status: Accepted (supersedes the data volumes in ADR-0003)
- Date: 2026-12-17

## Context
Synthea exports only the last 10 years of detailed records by default
(exporter.years_of_history = 10). Encounters jump from ~82k (2016) to ~213k (2017).
As a result, labs were 90-100% missing for patients diagnosed before 2010 but under 5%
for the 2020s, and the outcome rate rose from ~4% (2000s) to 16.6% (2020s).
A model would learn "recent diagnosis = high risk", an export artifact.

## Decision
Regenerate with --exporter.years_of_history 0 (full history), same seeds, reference date
and population. Rebuild every layer with the existing scripts.

## Consequences
- Recording completeness no longer depends on calendar era; the 2-year and 3-year
  lookbacks are populated for every cohort patient.
- Raw data is several times larger. Same pipeline, more storage and longer runs.
- Checks to confirm: records_per_year has no 2016/2017 cliff; missingness_by_decade
  and outcome rate by decade are roughly flat.
