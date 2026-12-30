-- 10_severity_before_after_2020.sql
-- Serious and fatal share by period, using complete years only (2026 is partial).
SELECT
    CASE
        WHEN year < 2020  THEN '1 before 2020'
        WHEN year = 2020  THEN '2 2020'
        ELSE                   '3 2021-2025'
    END                                                AS period,
    COUNT(*)                                           AS crashes,
    ROUND(AVG(serious), 3)                             AS serious_share,
    ROUND(AVG(CASE WHEN severity = 1 THEN 1.0 ELSE 0.0 END), 4) AS fatal_share
FROM model_table
WHERE year <= 2025
GROUP BY period
ORDER BY period;
