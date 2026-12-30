"""Project-wide settings: paths, data sources, column groups and split years.

Anything you might want to tweak lives here, so the rest of the code doesn't
hard-code magic values.
"""

from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
# Works when the package is installed in editable mode (`pip install -e .`).
# Set CRASHRISK_ROOT to override.
PROJECT_ROOT = Path(os.environ.get("CRASHRISK_ROOT", Path(__file__).resolve().parents[2]))

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"  # real downloaded CSVs (git-ignored)
FAKE_DIR = DATA_DIR / "fake"  # synthetic CSVs for tests/demo (git-ignored)
PROCESSED_DIR = DATA_DIR / "processed"
DB_PATH = PROCESSED_DIR / "crashes.duckdb"
EXPORTS_DIR = PROCESSED_DIR / "exports"  # CSV extracts for Power BI / Tableau

SQL_DIR = PROJECT_ROOT / "sql"
BUILD_SQL_DIR = SQL_DIR / "build"  # run in order to build the database
ANALYSIS_SQL_DIR = SQL_DIR / "analysis"  # one query per file, for EDA

REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
MODELS_DIR = PROJECT_ROOT / "models"

# --------------------------------------------------------------------------
# Data source: Victoria Road Crash Data (Department of Transport and Planning)
# Licence: CC BY 4.0. Attribute the source in anything you publish.
# Dataset page: https://opendata.transport.vic.gov.au/dataset/victoria-road-crash-data
# If a download 404s, the portal has moved the file: grab the new link from
# the dataset page and update it here.
# --------------------------------------------------------------------------
_BASE = (
    "https://opendata.transport.vic.gov.au/dataset/"
    "bb77800e-1857-4edc-bf9e-e188437a1c8e/resource"
)

SOURCES: dict[str, str] = {
    "accident": f"{_BASE}/20772c1a-8b19-424a-a733-eb84f725f611/download/accident.csv",
    "person": f"{_BASE}/60c8fc0c-2806-40f3-bb33-5c52691120e8/download/person.csv",
    "vehicle": f"{_BASE}/6d0b21f7-583a-4991-a168-f15a70c13ec4/download/vehicle.csv",
    "node": f"{_BASE}/466fd3b5-201b-42b5-b10d-e926324fa215/download/node.csv",
    "road_surface_cond": f"{_BASE}/17965f05-2dda-4351-b32c-67038c74b6b3/download/road_surface_cond.csv",
    "atmospheric_cond": f"{_BASE}/27986d89-f1fd-4f35-880a-d5be0deaa741/download/atmospheric_cond.csv",
    "accident_event": f"{_BASE}/a75c1a99-7d30-4b39-b96d-fec3bf62ff3f/download/accident_event.csv",
    "accident_location": f"{_BASE}/e1beb92b-5836-448a-9769-e7aa6a9e7413/download/accident_location.csv",
    "sub_dca": f"{_BASE}/41e4df8c-920e-4b01-93d2-b3d02c4b3c27/download/sub_dca.csv",
}

DCA_CHART_URL = (
    f"{_BASE}/b658d974-4ff1-4de2-9c12-e47bb0fdbbac/download/dca_chart_and_sub_dca_codes.pdf"
)

# Columns the pipeline relies on, per table (names after normalisation:
# upper case, spaces/hyphens -> underscores). Taken from the official data
# dictionary. If the publisher renames a column, `crashrisk check` will tell
# you which one, and this is the place to fix it.
REQUIRED_COLUMNS: dict[str, list[str]] = {
    "accident": [
        "ACCIDENT_NO", "ACCIDENT_DATE", "ACCIDENT_TIME", "ACCIDENT_TYPE", "DAY_OF_WEEK",
        "DCA_CODE", "LIGHT_CONDITION", "NO_OF_VEHICLES", "ROAD_GEOMETRY", "SEVERITY",
        "SPEED_ZONE", "NO_PERSONS_KILLED", "NO_PERSONS_INJ_2", "NO_PERSONS_INJ_3",
        "NO_PERSONS_NOT_INJ",
    ],
    "person": [
        "ACCIDENT_NO", "PERSON_ID", "VEHICLE_ID", "SEX", "AGE_GROUP", "INJ_LEVEL",
        "HELMET_BELT_WORN", "ROAD_USER_TYPE",
    ],
    "vehicle": ["ACCIDENT_NO", "VEHICLE_ID", "VEHICLE_YEAR_MANUF", "VEHICLE_TYPE"],
    "node": [
        "ACCIDENT_NO", "NODE_ID", "NODE_TYPE", "LGA_NAME", "DEG_URBAN_NAME",
        "LATITUDE", "LONGITUDE",
    ],
    "road_surface_cond": ["ACCIDENT_NO", "SURFACE_COND"],
    "atmospheric_cond": ["ACCIDENT_NO", "ATMOSPH_COND"],
}

REQUIRED_TABLES = list(REQUIRED_COLUMNS)

# Columns the SQL uses if present. If a file lacks one, db.py adds it as an
# empty column and the SQL falls back to the lookup tables in 00_lookups.sql.
OPTIONAL_COLUMNS: dict[str, list[str]] = {
    "accident": ["ACCIDENT_TYPE_DESC", "DCA_DESC", "ROAD_GEOMETRY_DESC", "POLICE_ATTEND", "RMA"],
    "person": ["INJ_LEVEL_DESC", "ROAD_USER_TYPE_DESC"],
    "vehicle": ["VEHICLE_TYPE_DESC"],
    "road_surface_cond": ["SURFACE_COND_DESC", "SURFACE_COND_SEQ"],
    "atmospheric_cond": ["ATMOSPH_COND_DESC", "ATMOSPH_COND_SEQ"],
}

# --------------------------------------------------------------------------
# Modelling
# --------------------------------------------------------------------------
# Target: among injury crashes (SEVERITY 1-3), was it fatal or serious (1-2)?
# The published data is effectively injury crashes only (the Nov 2026 snapshot
# had just 4 SEVERITY 4 rows); sql/build/02_model_table.sql drops those few.
TARGET = "serious"

# Features describe conditions that exist BEFORE or AT the moment of the crash.
NUMERIC_FEATURES = ["speed_zone_kmh", "no_of_vehicles", "n_persons", "oldest_vehicle_age"]

BINARY_FEATURES = [
    "has_pedestrian", "has_bicycle", "has_motorcycle", "has_heavy_vehicle",
    "has_young_driver", "has_older_driver", "any_unrestrained",
    "surface_not_dry", "raining", "low_visibility", "strong_winds", "is_weekend",
]

CATEGORICAL_FEATURES = [
    "time_of_day", "light_condition_desc", "road_geometry_desc", "node_type", "deg_urban_name",
    "road_class",
]

# Describe what kind of crash happened. Useful for "which crash types are most
# severe", but they're not pre-crash conditions, so they live in a separate
# feature set. Compare the two sets in your write-up.
CRASH_TYPE_FEATURES = ["accident_type_desc", "dca_group"]

FEATURE_SETS: dict[str, dict[str, list[str]]] = {
    "pre_crash": {
        "numeric": NUMERIC_FEATURES,
        "binary": BINARY_FEATURES,
        "categorical": CATEGORICAL_FEATURES,
    },
    "with_crash_type": {
        "numeric": NUMERIC_FEATURES,
        "binary": BINARY_FEATURES,
        "categorical": CATEGORICAL_FEATURES + CRASH_TYPE_FEATURES,
    },
}
DEFAULT_FEATURE_SET = "pre_crash"

# Columns that encode the outcome (or are only known after it). They must
# never be used as features; tests/test_features.py enforces this.
LEAKAGE_COLUMNS = {
    "serious", "severity", "no_persons_killed", "no_persons_inj_2", "no_persons_inj_3",
    "no_persons_not_inj", "inj_level", "taken_hospital", "ejected_code", "police_attend",
    "level_of_damage", "towed_away_flag", "caught_fire",
}

# Temporal split: train on the past, tune on the middle, test on the most
# recent years. This mimics using the model on future crashes and is more
# honest than a random split. Inclusive year ranges; None = open-ended.
# The test range stops at 2025 because the November 2026 snapshot had only
# 228 crashes for 2026 (publishing lag). Move it on once 2026 is complete.
# Crashes outside every range (e.g. a partial 2026) are simply not modelled.
SPLIT_YEARS = {
    "train": (None, 2020),
    "valid": (2021, 2022),
    "test": (2023, 2025),
}

RANDOM_STATE = 42
