CREATE TABLE curated_encounters
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}curated/encounters/')
AS
SELECT
  id AS encounter_id,
  patient AS patient_id,
  CAST(from_iso8601_timestamp("start") AS timestamp) AS start_ts,
  CAST(from_iso8601_timestamp(NULLIF("stop", '')) AS timestamp) AS stop_ts,
  encounterclass AS encounter_class
FROM raw_encounters;
