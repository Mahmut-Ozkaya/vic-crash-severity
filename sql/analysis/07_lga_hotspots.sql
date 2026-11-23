-- 07_lga_hotspots.sql
-- Fatal/serious crashes by local government area (LGA), last 5 full years.
-- Raw counts favour big LGAs. Stretch goal: join ABS population or road-length
-- data to get rates per 100,000 people (see PLAN.md).
WITH recent AS (
    SELECT * FROM model_table
    WHERE year BETWEEN (SELECT max(year) FROM model_table) - 5
                   AND (SELECT max(year) FROM model_table) - 1
)
SELECT
    lga_name,
    count(*) AS injury_crashes,
    sum(serious) AS fatal_or_serious,
    round(avg(serious) * 100, 1) AS pct_fatal_or_serious
FROM recent
WHERE lga_name IS NOT NULL
GROUP BY lga_name
ORDER BY fatal_or_serious DESC
LIMIT 25;
