SELECT 'patients' AS table_name, COUNT(*) AS n FROM raw_patients
UNION ALL SELECT 'encounters', COUNT(*) FROM raw_encounters
UNION ALL SELECT 'conditions', COUNT(*) FROM raw_conditions
UNION ALL SELECT 'medications', COUNT(*) FROM raw_medications
UNION ALL SELECT 'observations', COUNT(*) FROM raw_observations
ORDER BY table_name;
