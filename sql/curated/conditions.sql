CREATE TABLE curated_conditions
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}curated/conditions/')
AS
SELECT
  patient AS patient_id,
  NULLIF(encounter, '') AS encounter_id,
  CAST(substr("start", 1, 10) AS date) AS onset_date,
  CAST(substr(NULLIF("stop", ''), 1, 10) AS date) AS resolved_date,
  "system" AS code_system,
  code
FROM raw_conditions;
