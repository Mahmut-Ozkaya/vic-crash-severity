-- 05_road_users.sql
-- Person-level outcomes: which road users are most likely to be killed or
-- seriously injured when they're involved in an injury crash?
SELECT
    p.road_user_type_desc,
    count(*) AS people,
    round(avg(CASE WHEN p.inj_level = 1 THEN 1.0 ELSE 0 END) * 100, 2) AS pct_killed,
    round(avg(CASE WHEN p.inj_level IN (1, 2) THEN 1.0 ELSE 0 END) * 100, 1) AS pct_killed_or_serious
FROM person p
JOIN model_table m USING (accident_no)
WHERE p.road_user_type_desc IS NOT NULL
GROUP BY p.road_user_type_desc
ORDER BY pct_killed_or_serious DESC;
