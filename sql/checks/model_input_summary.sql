SELECT
  COUNT(*) AS patients,
  SUM(outcome_acute_365d) AS outcomes,
  ROUND(AVG(outcome_acute_365d) * 100, 1) AS outcome_pct,
  ROUND(AVG(age_at_index), 1) AS mean_age,
  ROUND(AVG(IF(hba1c_latest IS NULL, 1.0, 0.0)) * 100, 1) AS hba1c_missing_pct,
  ROUND(AVG(IF(bmi_latest IS NULL, 1.0, 0.0)) * 100, 1) AS bmi_missing_pct,
  ROUND(AVG(IF(sbp_latest IS NULL, 1.0, 0.0)) * 100, 1) AS sbp_missing_pct,
  ROUND(AVG(IF(egfr_latest IS NULL, 1.0, 0.0)) * 100, 1) AS egfr_missing_pct
FROM model_input;
