-- 01_severity_by_year.sql
-- Injury crashes per year, split by severity, with the share that were fatal or serious.
-- Look for: a trend, a COVID dip in 2020-21, and whether the latest year is
-- incomplete (the data is published with a lag of about 7 months).
SELECT
    year,
    count(*) AS crashes,
    sum(CASE WHEN severity = 1 THEN 1 ELSE 0 END) AS fatal,
    sum(CASE WHEN severity = 2 THEN 1 ELSE 0 END) AS serious_injury,
    sum(CASE WHEN severity = 3 THEN 1 ELSE 0 END) AS other_injury,
    round(avg(serious) * 100, 1) AS pct_fatal_or_serious
FROM model_table
GROUP BY year
ORDER BY year;
