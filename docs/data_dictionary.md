# Data dictionary

Synthea CSVs are loaded unchanged into `raw_*` tables (every column, all strings).
The `curated_*` tables keep only the columns below, renamed to snake_case and properly typed.
Names, SSNs, addresses and costs are synthetic but never leave the raw layer.

## Curated tables

| Curated table.column | Raw Synthea column | Type | Meaning |
| --- | --- | --- | --- |
| patients.patient_id | patients.Id | string | Patient key |
| patients.birth_date | patients.BIRTHDATE | date | Date of birth |
| patients.death_date | patients.DEATHDATE | date, null if alive | Date of death |
| patients.gender | patients.GENDER | string (M/F) | Recorded sex |
| encounters.encounter_id | encounters.Id | string | Encounter key |
| encounters.patient_id | encounters.PATIENT | string | Patient key |
| encounters.start_ts / stop_ts | encounters.START / STOP | timestamp (UTC) | Encounter period |
| encounters.encounter_class | encounters.ENCOUNTERCLASS | string | ambulatory, emergency, inpatient, ... |
| conditions.patient_id | conditions.PATIENT | string | Patient key |
| conditions.onset_date / resolved_date | conditions.START / STOP | date | Condition period |
| conditions.code_system, code | conditions.SYSTEM, CODE | string | Diagnosis code (SNOMED CT) |
| medications.patient_id | medications.PATIENT | string | Patient key |
| medications.start_ts / stop_ts | medications.START / STOP | timestamp | Medication period |
| medications.code | medications.CODE | string (RxNorm) | Medication code |
| observations.patient_id | observations.PATIENT | string | Patient key |
| observations.observed_ts | observations.DATE | timestamp | Observation time |
| observations.code | observations.CODE | string (LOINC) | Observation code |
| observations.value_text | observations.VALUE | string | Result as recorded |
| observations.value_numeric | observations.VALUE | double, null if not numeric | Result as a number |
| observations.units, value_type | observations.UNITS, TYPE | string | Unit; numeric or text |

## model_input (one row per cohort patient)

Prediction time is the end of the index day (ADR-0006).

| Column | Definition |
| --- | --- |
| patient_id, index_date | Patient and date of first type 2 diabetes diagnosis (SNOMED 44054006) |
| age_at_index, gender | Whole years at index; recorded sex |
| prior_ambulatory_2y, prior_emergency_2y, prior_inpatient_2y, prior_urgentcare_2y | Encounters of that class in the 730 days strictly before index |
| prior_prediabetes | 1 if prediabetes (SNOMED 714628002) began before index |
| active_conditions_at_index | Distinct conditions begun before index and not resolved before it |
| active_medications_at_index | Distinct medications started before index and not stopped before it |
| hba1c_latest, bmi_latest, sbp_latest, egfr_latest | Latest value in the 3 years up to and including index (LOINC 4548-4, 39156-5, 8480-6, 33914-3); null if none |
| audit_* | Latest source date used by each feature group; for the leakage check only, never a model input |
| outcome_acute_365d | 1 if an emergency or inpatient encounter starts 1 to 365 days after index |

## Cohort rules

Adults (18+) at first type 2 diabetes diagnosis, excluding cystic-fibrosis-related diabetes
(SNOMED 427089005), with an encounter at least 730 days before index and 365 days of
follow-up (alive, and index at least 365 days before the 2026-12-01 data end).
