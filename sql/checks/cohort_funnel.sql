SELECT
  COUNT(*) AS t2d_patients,
  COUNT_IF(NOT cf_diabetes) AS after_cf_exclusion,
  COUNT_IF(NOT cf_diabetes AND adult_at_index) AS adults,
  COUNT_IF(NOT cf_diabetes AND adult_at_index AND has_2y_lookback) AS with_2y_lookback,
  COUNT_IF(NOT cf_diabetes AND adult_at_index AND has_2y_lookback AND has_365d_followup)
    AS final_cohort
FROM cohort_candidates;
