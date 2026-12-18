CREATE TABLE curated_observations
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}curated/observations/')
AS
SELECT
  patient AS patient_id,
  CAST(from_iso8601_timestamp("date") AS timestamp) AS observed_ts,
  code,
  NULLIF("value", '') AS value_text,
  CASE WHEN "type" = 'numeric' THEN try_cast("value" AS double) END AS value_numeric,
  NULLIF(units, '') AS units,
  "type" AS value_type
FROM raw_observations;
