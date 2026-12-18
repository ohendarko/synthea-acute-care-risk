SELECT year(start_ts) AS yr, COUNT(*) AS encounters
FROM curated_encounters
WHERE year(start_ts) BETWEEN 2005 AND 2026
GROUP BY 1
ORDER BY 1;
