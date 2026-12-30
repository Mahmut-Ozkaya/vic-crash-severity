-- 01_clean_tables.sql
-- Turn the all-text raw_* tables into typed, cleaned tables.
-- Rules used throughout:
--   * TRY_CAST, so a malformed value becomes NULL instead of crashing the build
--   * trim() and NULLIF(x, '') so blank strings count as missing
--   * prefer the publisher's *_DESC text and fall back to our lookup tables
-- Optional *_DESC columns are added as NULL by db.py if a file lacks them.

-- ---------------------------------------------------------------------------
-- accident: one row per crash
-- ---------------------------------------------------------------------------
CREATE OR REPLACE TABLE accident AS
WITH typed AS (
    SELECT
        trim(ACCIDENT_NO) AS accident_no,
        COALESCE(
            try_strptime(trim(ACCIDENT_DATE), '%Y-%m-%d'),
            try_strptime(trim(ACCIDENT_DATE), '%d/%m/%Y'),
            try_strptime(trim(ACCIDENT_DATE), '%Y%m%d')
        )::DATE AS accident_date,
        -- Times look like '07.30.00' or '07:30:00'. Police often round them,
        -- so we only keep the hour.
        TRY_CAST(regexp_extract(ACCIDENT_TIME, '^\s*(\d{1,2})', 1) AS INTEGER) AS hour,
        TRY_CAST(ACCIDENT_TYPE AS INTEGER) AS accident_type,
        NULLIF(trim(ACCIDENT_TYPE_DESC), '') AS accident_type_desc_raw,
        TRY_CAST(DCA_CODE AS INTEGER) AS dca_code,
        NULLIF(trim(DCA_DESC), '') AS dca_desc,
        TRY_CAST(LIGHT_CONDITION AS INTEGER) AS light_condition,
        TRY_CAST(ROAD_GEOMETRY AS INTEGER) AS road_geometry,
        NULLIF(trim(ROAD_GEOMETRY_DESC), '') AS road_geometry_desc_raw,
        COALESCE(NULLIF(trim(RMA), ''), 'Unknown') AS road_class,
        TRY_CAST(SEVERITY AS INTEGER) AS severity,
        TRY_CAST(SPEED_ZONE AS INTEGER) AS speed_zone_code,
        TRY_CAST(NO_OF_VEHICLES AS INTEGER) AS no_of_vehicles,
        TRY_CAST(NO_PERSONS_KILLED AS INTEGER) AS no_persons_killed,
        TRY_CAST(NO_PERSONS_INJ_2 AS INTEGER) AS no_persons_inj_2,
        TRY_CAST(NO_PERSONS_INJ_3 AS INTEGER) AS no_persons_inj_3,
        TRY_CAST(NO_PERSONS_NOT_INJ AS INTEGER) AS no_persons_not_inj,
        TRY_CAST(POLICE_ATTEND AS INTEGER) AS police_attend
    FROM raw_accident
    WHERE NULLIF(trim(ACCIDENT_NO), '') IS NOT NULL
    -- If an ACCIDENT_NO appears twice, keep one copy. Notebook 01 counts how
    -- often this happens: that's a data-quality finding worth reporting.
    QUALIFY row_number() OVER (PARTITION BY trim(ACCIDENT_NO) ORDER BY ACCIDENT_DATE) = 1
)
SELECT
    t.accident_no,
    t.accident_date,
    year(t.accident_date) AS year,
    month(t.accident_date) AS month,
    dayname(t.accident_date) AS day_name,
    dayofweek(t.accident_date) IN (0, 6) AS is_weekend,  -- 0 = Sunday in DuckDB
    t.hour,
    CASE
        WHEN t.hour IS NULL OR t.hour > 23 THEN 'Unknown'
        WHEN t.hour < 6 THEN '1 Night (0-5)'
        WHEN t.hour < 10 THEN '2 Morning peak (6-9)'
        WHEN t.hour < 15 THEN '3 Daytime (10-14)'
        WHEN t.hour < 19 THEN '4 Evening peak (15-18)'
        ELSE '5 Evening (19-23)'
    END AS time_of_day,
    t.accident_type,
    COALESCE(t.accident_type_desc_raw, lat.accident_type_desc, 'Code ' || t.accident_type)
        AS accident_type_desc,
    t.dca_code,
    t.dca_desc,
    -- DCA ranges come from the data dictionary; the DCA chart PDF has full detail.
    CASE
        WHEN t.dca_code BETWEEN 100 AND 109 THEN 'Pedestrian'
        WHEN t.dca_code BETWEEN 110 AND 119 THEN 'Vehicles from adjacent directions (intersection)'
        WHEN t.dca_code BETWEEN 120 AND 129 THEN 'Vehicles from opposing directions'
        WHEN t.dca_code BETWEEN 130 AND 139 THEN 'Vehicles from same direction'
        WHEN t.dca_code BETWEEN 140 AND 149 THEN 'Manoeuvring (U-turn, parking, driveway)'
        WHEN t.dca_code BETWEEN 150 AND 159 THEN 'Overtaking'
        WHEN t.dca_code BETWEEN 160 AND 169 THEN 'On path (parked vehicle, obstruction)'
        WHEN t.dca_code BETWEEN 170 AND 189 THEN 'Off path (run off road)'
        WHEN t.dca_code BETWEEN 190 AND 199 THEN 'Miscellaneous'
        ELSE 'Other / unknown'
    END AS dca_group,
    t.light_condition,
    COALESCE(llc.light_condition_desc, 'Unknown') AS light_condition_desc,
    t.road_geometry,
    COALESCE(t.road_geometry_desc_raw, lrg.road_geometry_desc, 'Unknown') AS road_geometry_desc,
    t.severity,
    ls.severity_desc,
    t.speed_zone_code,
    -- 777 = other limit, 888 = camping grounds / off road, 999 = not known
    CASE WHEN t.speed_zone_code BETWEEN 10 AND 130 THEN t.speed_zone_code END AS speed_zone_kmh,
    CASE
        WHEN t.speed_zone_code BETWEEN 10 AND 130 THEN lpad(t.speed_zone_code::VARCHAR, 3, '0') || ' km/h'
        WHEN t.speed_zone_code = 777 THEN 'Other limit'
        WHEN t.speed_zone_code = 888 THEN 'Off road'
        ELSE 'Unknown'
    END AS speed_zone_label,
    t.no_of_vehicles,
    t.no_persons_killed,
    t.no_persons_inj_2,
    t.no_persons_inj_3,
    t.no_persons_not_inj,
    t.police_attend,
    t.road_class
FROM typed t
LEFT JOIN lkp_accident_type lat ON lat.accident_type = t.accident_type
LEFT JOIN lkp_light_condition llc ON llc.light_condition = t.light_condition
LEFT JOIN lkp_road_geometry lrg ON lrg.road_geometry = t.road_geometry
LEFT JOIN lkp_severity ls ON ls.severity = t.severity;

-- ---------------------------------------------------------------------------
-- person: one row per person involved in a crash
-- ---------------------------------------------------------------------------
CREATE OR REPLACE TABLE person AS
SELECT
    trim(r.ACCIDENT_NO) AS accident_no,
    trim(r.PERSON_ID) AS person_id,
    NULLIF(trim(r.VEHICLE_ID), '') AS vehicle_id,
    NULLIF(upper(trim(r.SEX)), '') AS sex,
    NULLIF(trim(r.AGE_GROUP), '') AS age_group,
    -- '17-21' -> 17, '70+' -> 70, 'Unknown' -> NULL
    TRY_CAST(regexp_extract(r.AGE_GROUP, '(\d+)', 1) AS INTEGER) AS age_group_lower,
    TRY_CAST(r.INJ_LEVEL AS INTEGER) AS inj_level,
    COALESCE(NULLIF(trim(r.INJ_LEVEL_DESC), ''), li.inj_level_desc) AS inj_level_desc,
    TRY_CAST(r.HELMET_BELT_WORN AS INTEGER) AS helmet_belt_worn,
    lh.helmet_belt_worn_desc,
    TRY_CAST(r.ROAD_USER_TYPE AS INTEGER) AS road_user_type,
    COALESCE(NULLIF(trim(r.ROAD_USER_TYPE_DESC), ''), lr.road_user_type_desc) AS road_user_type_desc
FROM raw_person r
LEFT JOIN lkp_inj_level li ON li.inj_level = TRY_CAST(r.INJ_LEVEL AS INTEGER)
LEFT JOIN lkp_helmet_belt_worn lh ON lh.helmet_belt_worn = TRY_CAST(r.HELMET_BELT_WORN AS INTEGER)
LEFT JOIN lkp_road_user_type lr ON lr.road_user_type = TRY_CAST(r.ROAD_USER_TYPE AS INTEGER);

-- ---------------------------------------------------------------------------
-- vehicle: one row per vehicle involved in a crash
-- ---------------------------------------------------------------------------
CREATE OR REPLACE TABLE vehicle AS
SELECT
    trim(ACCIDENT_NO) AS accident_no,
    trim(VEHICLE_ID) AS vehicle_id,
    TRY_CAST(VEHICLE_YEAR_MANUF AS INTEGER) AS vehicle_year_manuf,
    TRY_CAST(VEHICLE_TYPE AS INTEGER) AS vehicle_type,
    NULLIF(trim(VEHICLE_TYPE_DESC), '') AS vehicle_type_desc
FROM raw_vehicle;

-- ---------------------------------------------------------------------------
-- node: crash location (one row per crash)
-- Data-quality issue found in the real file (Nov 2026 snapshot): node.csv has
-- ~407k rows for ~201k crashes. Most crashes appear twice as exact duplicates,
-- and ~3,150 crashes have rows that differ only in DEG_URBAN_NAME (e.g.
-- MELB_URBAN vs MELBOURNE_CBD, RURAL_VICTORIA vs SMALL_TOWNS). We keep one row
-- per crash, preferring the more specific (more urban) class so the choice is
-- deterministic. It's a judgement call: say so in your write-up.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE TABLE node AS
SELECT
    trim(ACCIDENT_NO) AS accident_no,
    TRY_CAST(NODE_ID AS BIGINT) AS node_id,
    CASE upper(trim(NODE_TYPE))
        WHEN 'I' THEN 'Intersection'
        WHEN 'N' THEN 'Non-intersection'
        WHEN 'O' THEN 'Off road'
        WHEN 'U' THEN 'Unknown'
        ELSE COALESCE(NULLIF(trim(NODE_TYPE), ''), 'Unknown')
    END AS node_type,
    NULLIF(trim(LGA_NAME), '') AS lga_name,
    COALESCE(NULLIF(trim(DEG_URBAN_NAME), ''), 'Unknown') AS deg_urban_name,
    -- Keep coordinates only if they fall inside (roughly) Victoria.
    CASE WHEN TRY_CAST(LATITUDE AS DOUBLE) BETWEEN -39.3 AND -33.9
         THEN TRY_CAST(LATITUDE AS DOUBLE) END AS latitude,
    CASE WHEN TRY_CAST(LONGITUDE AS DOUBLE) BETWEEN 140.9 AND 150.1
         THEN TRY_CAST(LONGITUDE AS DOUBLE) END AS longitude
FROM raw_node
QUALIFY row_number() OVER (
    PARTITION BY trim(ACCIDENT_NO)
    ORDER BY
        TRY_CAST(NODE_ID AS BIGINT),
        CASE upper(trim(DEG_URBAN_NAME))
            WHEN 'MELBOURNE_CBD' THEN 1
            WHEN 'MELB_URBAN' THEN 2
            WHEN 'LARGE_PROVINCIAL_CITIES' THEN 3
            WHEN 'SMALL_CITIES' THEN 4
            WHEN 'TOWNS' THEN 5
            WHEN 'SMALL_TOWNS' THEN 6
            WHEN 'RURAL_VICTORIA' THEN 7
            ELSE 8  -- blank / unknown last
        END
) = 1;

-- ---------------------------------------------------------------------------
-- road surface and weather: can have several rows per crash (SEQ column)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE TABLE road_surface_cond AS
SELECT
    trim(r.ACCIDENT_NO) AS accident_no,
    TRY_CAST(r.SURFACE_COND AS INTEGER) AS surface_cond,
    COALESCE(NULLIF(trim(r.SURFACE_COND_DESC), ''), l.surface_cond_desc) AS surface_cond_desc,
    TRY_CAST(r.SURFACE_COND_SEQ AS INTEGER) AS seq
FROM raw_road_surface_cond r
LEFT JOIN lkp_surface_cond l ON l.surface_cond = TRY_CAST(r.SURFACE_COND AS INTEGER);

CREATE OR REPLACE TABLE atmospheric_cond AS
SELECT
    trim(r.ACCIDENT_NO) AS accident_no,
    TRY_CAST(r.ATMOSPH_COND AS INTEGER) AS atmosph_cond,
    COALESCE(NULLIF(trim(r.ATMOSPH_COND_DESC), ''), l.atmosph_cond_desc) AS atmosph_cond_desc,
    TRY_CAST(r.ATMOSPH_COND_SEQ AS INTEGER) AS seq
FROM raw_atmospheric_cond r
LEFT JOIN lkp_atmosph_cond l ON l.atmosph_cond = TRY_CAST(r.ATMOSPH_COND AS INTEGER);
