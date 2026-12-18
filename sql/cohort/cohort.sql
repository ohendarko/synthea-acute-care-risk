-- Adults with new type 2 diabetes, 2 years of history before and 365 days of follow-up after.
CREATE TABLE cohort
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}derived/cohort/')
AS
SELECT patient_id, index_date, gender, age_at_index
FROM cohort_candidates
WHERE NOT cf_diabetes
  AND adult_at_index
  AND has_2y_lookback
  AND has_365d_followup;
