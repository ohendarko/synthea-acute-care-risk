SELECT table_name, raw_rows, curated_rows, raw_rows = curated_rows AS rows_match
FROM (
  SELECT 'patients' AS table_name,
         (SELECT COUNT(*) FROM raw_patients) AS raw_rows,
         (SELECT COUNT(*) FROM curated_patients) AS curated_rows
  UNION ALL SELECT 'encounters',
         (SELECT COUNT(*) FROM raw_encounters), (SELECT COUNT(*) FROM curated_encounters)
  UNION ALL SELECT 'conditions',
         (SELECT COUNT(*) FROM raw_conditions), (SELECT COUNT(*) FROM curated_conditions)
  UNION ALL SELECT 'medications',
         (SELECT COUNT(*) FROM raw_medications), (SELECT COUNT(*) FROM curated_medications)
  UNION ALL SELECT 'observations',
         (SELECT COUNT(*) FROM raw_observations), (SELECT COUNT(*) FROM curated_observations)
)
ORDER BY table_name;
