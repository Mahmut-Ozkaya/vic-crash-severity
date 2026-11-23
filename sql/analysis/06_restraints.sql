-- 06_restraints.sql
-- Vehicle occupants: injury outcome by seatbelt / helmet use.
-- Caution: this is association, not causation, and restraint use may be recorded
-- more carefully at serious crashes. Mention both in your write-up.
-- In the Nov 2026 snapshot about 28% of all person rows had restraint use
-- "Not known" (code 9), which is a big gap; check how it varies by severity.
SELECT
    p.helmet_belt_worn_desc,
    count(*) AS people,
    round(avg(CASE WHEN p.inj_level IN (1, 2) THEN 1.0 ELSE 0 END) * 100, 1) AS pct_killed_or_serious
FROM person p
JOIN model_table m USING (accident_no)
WHERE p.road_user_type IN (2, 3, 4, 5)  -- drivers, passengers, motorcyclists, pillions
  AND p.helmet_belt_worn_desc IS NOT NULL
GROUP BY p.helmet_belt_worn_desc
HAVING count(*) >= 30
ORDER BY pct_killed_or_serious DESC;
