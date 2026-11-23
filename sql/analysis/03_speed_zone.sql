-- 03_speed_zone.sql
-- Severity rate by posted speed limit, with a 95% Wilson confidence interval
-- (better behaved than the normal approximation for small groups and extreme rates).
WITH g AS (
    SELECT speed_zone_label, count(*) AS n, sum(serious) AS k
    FROM model_table
    GROUP BY speed_zone_label
)
SELECT
    speed_zone_label,
    n AS crashes,
    round(100.0 * k / n, 1) AS pct_fatal_or_serious,
    round(100.0 * ((k / n + 1.96^2 / (2 * n)) - 1.96 * sqrt((k / n) * (1 - k / n) / n + 1.96^2 / (4 * n^2)))
          / (1 + 1.96^2 / n), 1) AS ci_low,
    round(100.0 * ((k / n + 1.96^2 / (2 * n)) + 1.96 * sqrt((k / n) * (1 - k / n) / n + 1.96^2 / (4 * n^2)))
          / (1 + 1.96^2 / n), 1) AS ci_high
FROM g
ORDER BY speed_zone_label;
