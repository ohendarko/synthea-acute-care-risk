-- Does lab availability depend on the calendar era of diagnosis?
SELECT
  (year(index_date) / 10) * 10 AS index_decade,
  COUNT(*) AS patients,
  SUM(outcome_acute_365d) AS outcomes,
  ROUND(AVG(IF(hba1c_latest IS NULL, 1.0, 0.0)) * 100, 1) AS hba1c_missing_pct,
  ROUND(AVG(IF(bmi_latest IS NULL, 1.0, 0.0)) * 100, 1) AS bmi_missing_pct
FROM model_input
GROUP BY 1
ORDER BY 1;
