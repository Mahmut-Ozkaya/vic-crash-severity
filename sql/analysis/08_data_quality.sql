-- 08_data_quality.sql
-- How much was dropped or is missing? Put these numbers in your README:
-- a reviewer trusts results more when you show what you checked.
SELECT 'raw accident rows' AS check_name, count(*)::BIGINT AS value FROM raw_accident
UNION ALL SELECT 'distinct accident numbers (raw)', count(DISTINCT trim(ACCIDENT_NO)) FROM raw_accident
UNION ALL SELECT 'crashes after cleaning', count(*) FROM accident
UNION ALL SELECT 'crashes with unparseable date', count(*) FROM accident WHERE accident_date IS NULL
UNION ALL SELECT 'non-injury crashes (excluded)', count(*) FROM accident WHERE severity = 4
UNION ALL SELECT 'raw node (location) rows', count(*) FROM raw_node
UNION ALL SELECT 'crashes with duplicate node rows', count(*) FROM (
    SELECT trim(ACCIDENT_NO) FROM raw_node GROUP BY 1 HAVING count(*) > 1)
UNION ALL SELECT 'crashes with conflicting urbanisation class', count(*) FROM (
    SELECT trim(ACCIDENT_NO) FROM raw_node GROUP BY 1 HAVING count(DISTINCT DEG_URBAN_NAME) > 1)
UNION ALL SELECT 'crashes with no node row', count(*) FROM accident a
    WHERE NOT EXISTS (SELECT 1 FROM node n WHERE n.accident_no = a.accident_no)
UNION ALL SELECT 'rows in model_table', count(*) FROM model_table
UNION ALL SELECT 'model rows: unknown speed zone', count(*) FROM model_table WHERE speed_zone_kmh IS NULL
UNION ALL SELECT 'model rows: unknown hour', count(*) FROM model_table WHERE hour IS NULL
UNION ALL SELECT 'model rows: no coordinates', count(*) FROM model_table WHERE latitude IS NULL
UNION ALL SELECT 'model rows: no person records', count(*) FROM model_table WHERE n_persons IS NULL
UNION ALL SELECT 'people with restraint use not known', count(*) FROM person WHERE helmet_belt_worn = 9;
