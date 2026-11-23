-- 04_conditions.sql
-- Severity rate by light condition and road surface.
-- Compare dark-with-no-street-lights against dark-with-lights-on. Is the gap
-- about darkness itself, or about the kind of road where there are no lights
-- (rural, high-speed)? Check with notebook 01 or the model.
SELECT
    light_condition_desc,
    CASE WHEN surface_not_dry = 1 THEN 'Wet/slippery' ELSE 'Dry/unknown' END AS surface,
    count(*) AS crashes,
    round(avg(serious) * 100, 1) AS pct_fatal_or_serious
FROM model_table
GROUP BY ALL
HAVING count(*) >= 30
ORDER BY light_condition_desc, surface;
