-- 02_hour_by_weekday.sql
-- Crash counts and severity by hour of day x day of week (for a heatmap).
-- Counts mostly follow traffic volume; the severity rate is the more
-- interesting part. When are crashes most likely to be serious?
SELECT
    dayname(accident_date) AS day_name,
    dayofweek(accident_date) AS day_num,  -- 0 = Sunday
    hour,
    count(*) AS crashes,
    round(avg(serious) * 100, 1) AS pct_fatal_or_serious
FROM model_table
WHERE hour IS NOT NULL
GROUP BY ALL
ORDER BY day_num, hour;
