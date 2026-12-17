-- Every count after "patients" must be 0: no feature may use data on or after the index date.
SELECT
  COUNT(*) AS patients,
  COUNT_IF(audit_last_prior_encounter >= index_date) AS encounter_leaks,
  COUNT_IF(audit_last_prior_condition >= index_date) AS condition_leaks,
  COUNT_IF(audit_last_med_start >= index_date) AS medication_leaks,
  COUNT_IF(audit_last_lab_date >= index_date) AS lab_leaks
FROM model_input;
