SELECT COUNT(*) AS numeric_rows,
       COUNT_IF(value_numeric IS NULL) AS failed_to_parse
FROM curated_observations
WHERE value_type = 'numeric';
