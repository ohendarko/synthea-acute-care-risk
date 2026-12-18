CREATE TABLE curated_patients
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = 's3://${DATA_BUCKET}/${PREFIX}curated/patients/')
AS
SELECT
  id AS patient_id,
  CAST(NULLIF(birthdate, '') AS date) AS birth_date,
  CAST(NULLIF(deathdate, '') AS date) AS death_date,
  NULLIF(gender, '') AS gender
FROM raw_patients;
