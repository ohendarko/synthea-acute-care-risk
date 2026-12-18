-- 1 if any emergency or inpatient encounter starts in the 365 days after the index date.
-- The index day itself is excluded: the diagnosing visit is not an outcome.
CREATE TABLE outcome
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}derived/outcome/')
AS
SELECT
  c.patient_id,
  CASE WHEN COUNT(e.encounter_id) > 0 THEN 1 ELSE 0 END AS outcome_acute_365d
FROM cohort c
LEFT JOIN curated_encounters e
  ON e.patient_id = c.patient_id
 AND e.encounter_class IN ('emergency', 'inpatient')
 AND CAST(e.start_ts AS date) > c.index_date
 AND CAST(e.start_ts AS date) <= date_add('day', 365, c.index_date)
GROUP BY c.patient_id;
