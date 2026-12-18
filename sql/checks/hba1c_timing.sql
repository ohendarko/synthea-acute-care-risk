-- When are HbA1c results recorded relative to the index date?
WITH h AS (
  SELECT
    c.patient_id,
    c.index_date,
    MAX(CASE WHEN CAST(o.observed_ts AS date) <= c.index_date
             THEN CAST(o.observed_ts AS date) END) AS last_on_or_before,
    MIN(CASE WHEN CAST(o.observed_ts AS date) > c.index_date
             THEN CAST(o.observed_ts AS date) END) AS first_after
  FROM cohort c
  LEFT JOIN curated_observations o
    ON o.patient_id = c.patient_id
   AND o.code = '4548-4'
  GROUP BY c.patient_id, c.index_date
)
SELECT
  COUNT(*) AS patients,
  COUNT_IF(last_on_or_before = index_date) AS on_index_day,
  COUNT_IF(last_on_or_before < index_date
           AND date_diff('day', last_on_or_before, index_date) <= 1095) AS within_3y_before,
  COUNT_IF(date_diff('day', last_on_or_before, index_date) > 1095) AS only_older_than_3y,
  COUNT_IF(last_on_or_before IS NULL AND first_after IS NOT NULL) AS only_after_index,
  COUNT_IF(last_on_or_before IS NULL AND first_after IS NULL) AS never,
  approx_percentile(date_diff('day', index_date, first_after), 0.5) AS median_days_to_first_after
FROM h;
