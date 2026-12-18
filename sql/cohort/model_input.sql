-- One row per cohort patient: features plus outcome. Stage 5 trains on this table.
CREATE TABLE model_input
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}derived/model_input/')
AS
SELECT f.*, o.outcome_acute_365d
FROM features f
JOIN outcome o ON o.patient_id = f.patient_id;
