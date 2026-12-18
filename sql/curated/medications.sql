CREATE TABLE curated_medications
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}curated/medications/')
AS
SELECT
  patient AS patient_id,
  CAST(from_iso8601_timestamp("start") AS timestamp) AS start_ts,
  CAST(from_iso8601_timestamp(NULLIF("stop", '')) AS timestamp) AS stop_ts,
  code
FROM raw_medications;
