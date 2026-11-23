-- 00_lookups.sql
-- Lookup tables for coded fields, transcribed from the official data dictionary
-- (Victoria Road Crash Data, Department of Transport and Planning).
-- Where the publisher also ships a *_DESC column, 01_clean_tables.sql prefers it
-- and only falls back to these.

CREATE OR REPLACE TABLE lkp_severity AS
SELECT * FROM (VALUES
    (1, 'Fatal'),
    (2, 'Serious injury'),
    (3, 'Other injury'),
    (4, 'Non-injury')
) AS t(severity, severity_desc);

CREATE OR REPLACE TABLE lkp_light_condition AS
SELECT * FROM (VALUES
    (1, 'Day'),
    (2, 'Dusk/dawn'),
    (3, 'Dark, street lights on'),
    (4, 'Dark, street lights off'),
    (5, 'Dark, no street lights'),
    (6, 'Dark, street lights unknown'),
    (9, 'Unknown')
) AS t(light_condition, light_condition_desc);

CREATE OR REPLACE TABLE lkp_road_geometry AS
SELECT * FROM (VALUES
    (1, 'Cross intersection'),
    (2, 'T intersection'),
    (3, 'Y intersection'),
    (4, 'Multiple intersection'),
    (5, 'Not at intersection'),
    (6, 'Dead end'),
    (7, 'Road closure'),
    (8, 'Private property'),
    (9, 'Unknown')
) AS t(road_geometry, road_geometry_desc);

-- Checked against ACCIDENT_TYPE_DESC in the real data (Nov 2026 snapshot): they match.
CREATE OR REPLACE TABLE lkp_accident_type AS
SELECT * FROM (VALUES
    (1, 'Collision with vehicle'),
    (2, 'Struck pedestrian'),
    (3, 'Struck animal'),
    (4, 'Collision with a fixed object'),
    (5, 'Collision with some other object'),
    (6, 'Vehicle overturned (no collision)'),
    (7, 'Fall from or in moving vehicle'),
    (8, 'No collision and no object struck'),
    (9, 'Other accident')
) AS t(accident_type, accident_type_desc);

CREATE OR REPLACE TABLE lkp_inj_level AS
SELECT * FROM (VALUES
    (1, 'Fatality'),
    (2, 'Serious injury'),
    (3, 'Other injury'),
    (4, 'Not injured')
) AS t(inj_level, inj_level_desc);

CREATE OR REPLACE TABLE lkp_road_user_type AS
SELECT * FROM (VALUES
    (1, 'Pedestrian'),
    (2, 'Driver'),
    (3, 'Passenger'),
    (4, 'Motorcyclist'),
    (5, 'Pillion passenger'),
    (6, 'Bicyclist'),
    (7, 'Other driver'),
    (8, 'Other passenger'),
    (9, 'Not known'),
    (16, 'E-scooter rider')  -- in the real data, not in the data dictionary
) AS t(road_user_type, road_user_type_desc);

CREATE OR REPLACE TABLE lkp_helmet_belt_worn AS
SELECT * FROM (VALUES
    (1, 'Seatbelt worn'),
    (2, 'Seatbelt not worn'),
    (3, 'Child restraint worn'),
    (4, 'Child restraint not worn'),
    (5, 'Seatbelt/restraint not fitted'),
    (6, 'Crash helmet worn'),
    (7, 'Crash helmet not worn'),
    (8, 'Not appropriate'),
    (9, 'Not known')
) AS t(helmet_belt_worn, helmet_belt_worn_desc);

CREATE OR REPLACE TABLE lkp_surface_cond AS
SELECT * FROM (VALUES
    (1, 'Dry'), (2, 'Wet'), (3, 'Muddy'), (4, 'Snowy'), (5, 'Icy'), (9, 'Unknown')
) AS t(surface_cond, surface_cond_desc);

CREATE OR REPLACE TABLE lkp_atmosph_cond AS
SELECT * FROM (VALUES
    (1, 'Clear'), (2, 'Raining'), (3, 'Snowing'), (4, 'Fog'), (5, 'Smoke'),
    (6, 'Dust'), (7, 'Strong winds'), (9, 'Not known')
) AS t(atmosph_cond, atmosph_cond_desc);
