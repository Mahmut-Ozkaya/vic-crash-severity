-- 09_young_drivers_by_time.sql
-- Serious share for crashes with and without a young driver, by time of day.
SELECT
    time_of_day,
    has_young_driver,
    COUNT(*)                AS crashes,
    ROUND(AVG(serious), 3)  AS serious_share
FROM model_table
GROUP BY time_of_day, has_young_driver
HAVING COUNT(*) >= 50
ORDER BY time_of_day, has_young_driver;
