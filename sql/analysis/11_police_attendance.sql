-- 11_police_attendance.sql
-- Was the 2017-19 jump in the serious share a recording effect?
-- Splits each year's crashes by whether police attended the scene. If fewer
-- minor crashes were being recorded, the drop should be largest where police
-- did not attend.
SELECT
    m.year,
    sum(CASE WHEN m.serious = 0 AND a.police_attend = 1 THEN 1 ELSE 0 END) AS minor_attended,
    sum(CASE WHEN m.serious = 0 AND a.police_attend = 2 THEN 1 ELSE 0 END) AS minor_not_attended,
    sum(CASE WHEN m.serious = 1 AND a.police_attend = 1 THEN 1 ELSE 0 END) AS serious_attended,
    sum(CASE WHEN m.serious = 1 AND a.police_attend = 2 THEN 1 ELSE 0 END) AS serious_not_attended
FROM model_table m
JOIN accident a USING (accident_no)
WHERE m.year <= 2025
GROUP BY m.year
ORDER BY m.year;
