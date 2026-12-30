-- 02_model_table.sql
-- One row per injury crash, with the target and every candidate feature.
-- People, vehicles and conditions are many-rows-per-crash, so each one is
-- aggregated to the crash level first and then joined on.
--
-- Target: serious = 1 if the crash was fatal or caused a serious injury
-- (SEVERITY 1-2), 0 if it caused only other injuries (SEVERITY 3).
-- The dataset is published as injury crashes; the handful of SEVERITY 4
-- (non-injury) rows that slip through are dropped (4 in the Nov 2026 snapshot).

CREATE OR REPLACE TABLE model_table AS
WITH people AS (
    SELECT
        accident_no,
        count(*) AS n_persons,
        max(CASE WHEN road_user_type = 1 THEN 1 ELSE 0 END) AS has_pedestrian,
        -- Drivers or riders (road_user_type 2 or 4) in the 16-21 age bands
        max(CASE WHEN road_user_type IN (2, 4) AND age_group_lower BETWEEN 16 AND 21
                 THEN 1 ELSE 0 END) AS has_young_driver,
        max(CASE WHEN road_user_type IN (2, 4) AND age_group_lower >= 70
                 THEN 1 ELSE 0 END) AS has_older_driver,
        -- Seatbelt, child restraint or helmet not worn. Possible reporting bias:
        -- police may check this more carefully at serious crashes. Discuss it
        -- in your limitations.
        max(CASE WHEN helmet_belt_worn IN (2, 4, 7) THEN 1 ELSE 0 END) AS any_unrestrained
    FROM person
    GROUP BY accident_no
),
vehicles AS (
    SELECT
        v.accident_no,
        max(CASE WHEN v.vehicle_type IN (10, 11, 12) THEN 1 ELSE 0 END) AS has_motorcycle,
        max(CASE WHEN v.vehicle_type = 13 THEN 1 ELSE 0 END) AS has_bicycle,
        -- prime movers, rigid trucks, buses, heavy rigid > 4.5 t
        max(CASE WHEN v.vehicle_type IN (6, 7, 8, 60, 61, 62, 63, 72) THEN 1 ELSE 0 END)
            AS has_heavy_vehicle,
        max(CASE WHEN v.vehicle_year_manuf BETWEEN 1900 AND a.year + 1
                 THEN a.year - v.vehicle_year_manuf END) AS oldest_vehicle_age
    FROM vehicle v
    JOIN accident a USING (accident_no)
    GROUP BY v.accident_no
),
surface AS (
    SELECT accident_no,
           max(CASE WHEN surface_cond IN (2, 3, 4, 5) THEN 1 ELSE 0 END) AS surface_not_dry
    FROM road_surface_cond
    GROUP BY accident_no
),
weather AS (
    SELECT accident_no,
           max(CASE WHEN atmosph_cond = 2 THEN 1 ELSE 0 END) AS raining,
           max(CASE WHEN atmosph_cond IN (3, 4, 5, 6) THEN 1 ELSE 0 END) AS low_visibility,
           max(CASE WHEN atmosph_cond = 7 THEN 1 ELSE 0 END) AS strong_winds
    FROM atmospheric_cond
    GROUP BY accident_no
)
SELECT
    -- identifiers and context (not features)
    a.accident_no,
    a.accident_date,
    a.year,
    a.severity,
    a.severity_desc,
    n.lga_name,
    n.latitude,
    n.longitude,
    a.speed_zone_label,

    -- target
    CASE WHEN a.severity IN (1, 2) THEN 1 ELSE 0 END AS serious,

    -- time
    a.hour,
    a.time_of_day,
    a.is_weekend::INTEGER AS is_weekend,

    -- road and environment
    a.speed_zone_kmh,
    a.light_condition_desc,
    a.road_geometry_desc,
    a.road_class,
    COALESCE(n.node_type, 'Unknown') AS node_type,
    COALESCE(n.deg_urban_name, 'Unknown') AS deg_urban_name,
    COALESCE(s.surface_not_dry, 0) AS surface_not_dry,
    COALESCE(w.raining, 0) AS raining,
    COALESCE(w.low_visibility, 0) AS low_visibility,
    COALESCE(w.strong_winds, 0) AS strong_winds,

    -- who and what was involved
    a.no_of_vehicles,
    p.n_persons,
    COALESCE(p.has_pedestrian, 0) AS has_pedestrian,
    COALESCE(p.has_young_driver, 0) AS has_young_driver,
    COALESCE(p.has_older_driver, 0) AS has_older_driver,
    COALESCE(p.any_unrestrained, 0) AS any_unrestrained,
    COALESCE(v.has_motorcycle, 0) AS has_motorcycle,
    COALESCE(v.has_bicycle, 0) AS has_bicycle,
    COALESCE(v.has_heavy_vehicle, 0) AS has_heavy_vehicle,
    v.oldest_vehicle_age,

    -- crash type (only in the 'with_crash_type' feature set)
    a.accident_type_desc,
    a.dca_group
FROM accident a
LEFT JOIN node n USING (accident_no)
LEFT JOIN people p USING (accident_no)
LEFT JOIN vehicles v USING (accident_no)
LEFT JOIN surface s USING (accident_no)
LEFT JOIN weather w USING (accident_no)
WHERE a.severity IN (1, 2, 3)
  AND a.accident_date IS NOT NULL;
