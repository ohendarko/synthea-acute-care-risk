# Data dictionary

Only columns the pipeline uses. All other columns (names, SSN, address, costs) are
synthetic but are dropped at the curated layer: the model gets what it needs and nothing else.

## Columns

| Table | Column | Type | Meaning | Used for |
| --- | --- | --- | --- | --- |
| patients | Id | string (UUID) | Patient key | Joins |
| patients | BIRTHDATE | date | Date of birth | Age at index |
| patients | DEATHDATE | date, nullable | Date of death | Follow-up eligibility |
| patients | GENDER | string (M/F) | Recorded sex | Feature |
| conditions | PATIENT | string | Patient key | Joins |
| conditions | START | date | Onset date | Index date, prior-condition flags |
| conditions | STOP | date, nullable | Resolution date | Active-condition logic |
| conditions | SYSTEM, CODE | string | Code system and code | Cohort and flags |
| encounters | Id | string | Encounter key | Joins |
| encounters | PATIENT | string | Patient key | Joins |
| encounters | START | timestamp | Encounter start | Outcome window, prior utilization |
| encounters | ENCOUNTERCLASS | string | ambulatory, emergency, inpatient, ... | Outcome and utilization features |
| observations | PATIENT | string | Patient key | Joins |
| observations | DATE | timestamp | Observation time | Latest value before index |
| observations | CODE | string (LOINC) | Observation code | Lab and vital selection |
| observations | VALUE, UNITS, TYPE | string | Result, unit, numeric or text | Feature values |
| medications | PATIENT | string | Patient key | Joins |
| medications | START, STOP | timestamp | Medication period | Active-medication count at index |
| medications | CODE | string (RxNorm) | Medication code | Medication count |

## Codes confirmed in the generated data

| Code | System | Meaning | Role |
| --- | --- | --- | --- |
| 44054006 | SNOMED CT | Diabetes mellitus type 2 | Cohort entry (first occurrence = index date) |
| 427089005 | SNOMED CT | Diabetes mellitus due to cystic fibrosis | Exclusion |
| 714628002 | SNOMED CT | Prediabetes | Prior-history feature |
| 4548-4 | LOINC | Hemoglobin A1c | Latest value before index |
| 39156-5 | LOINC | Body mass index | Latest value before index |
| 8480-6 | LOINC | Systolic blood pressure | Latest value before index |
| 33914-3 | LOINC | eGFR (MDRD) | Latest value before index |

Encounter classes counted as the outcome: `emergency`, `inpatient`.
Complication codes "due to type 2 diabetes" are only usable when recorded strictly before index.
