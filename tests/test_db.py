import shutil

import duckdb
import pandas as pd
import pytest

from crashrisk.db import build_database, check_schema, normalise_name


def test_normalise_name():
    assert normalise_name(" Accident No ") == "ACCIDENT_NO"
    assert normalise_name("road-surface cond") == "ROAD_SURFACE_COND"
    assert normalise_name('"SEVERITY"') == "SEVERITY"


def test_schema_ok_on_fake_data(raw_dir):
    assert check_schema(raw_dir) == {}


def test_schema_reports_missing_column(raw_dir, tmp_path):
    for f in raw_dir.glob("*.csv"):
        shutil.copy(f, tmp_path / f.name)
    acc = pd.read_csv(tmp_path / "accident.csv").drop(columns=["SPEED_ZONE"])
    acc.to_csv(tmp_path / "accident.csv", index=False)
    assert check_schema(tmp_path) == {"accident": ["SPEED_ZONE"]}


def test_build_fails_loudly_when_file_missing(tmp_path):
    with pytest.raises(SystemExit, match="FILE MISSING"):
        build_database(tmp_path, tmp_path / "x.duckdb", verbose=False)


def test_model_table_is_one_row_per_crash(db_path):
    con = duckdb.connect(str(db_path), read_only=True)
    n, n_distinct = con.execute(
        "SELECT count(*), count(DISTINCT accident_no) FROM model_table"
    ).fetchone()
    assert n == n_distinct > 0


def test_cleaning_rules(db_path):
    con = duckdb.connect(str(db_path), read_only=True)
    # non-injury crashes are excluded and the target is strictly 0/1
    assert con.execute("SELECT count(*) FROM model_table WHERE severity NOT IN (1, 2, 3)").fetchone()[0] == 0
    assert {r[0] for r in con.execute("SELECT DISTINCT serious FROM model_table").fetchall()} == {0, 1}
    # the duplicate crash in the fake data was collapsed
    raw, clean = con.execute(
        "SELECT (SELECT count(*) FROM raw_accident), (SELECT count(*) FROM accident)"
    ).fetchone()
    assert raw == clean + 1
    # speed zones: 999 and blanks become NULL, real limits survive
    zones = {r[0] for r in con.execute("SELECT DISTINCT speed_zone_kmh FROM model_table").fetchall()}
    assert None in zones and 999 not in zones and 60 in zones
    # coordinates outside Victoria are dropped
    bad = con.execute(
        "SELECT count(*) FROM node WHERE latitude NOT BETWEEN -39.3 AND -33.9"
    ).fetchone()[0]
    assert bad == 0


URBAN_RANK = {"MELBOURNE_CBD": 1, "MELB_URBAN": 2, "LARGE_PROVINCIAL_CITIES": 3, "SMALL_CITIES": 4,
              "TOWNS": 5, "SMALL_TOWNS": 6, "RURAL_VICTORIA": 7}


def test_node_duplicates_resolved_deterministically(db_path):
    """The real node.csv repeats most crashes, sometimes with a conflicting
    urbanisation class. We keep one row per crash, preferring the more urban class."""
    con = duckdb.connect(str(db_path), read_only=True)
    n, n_distinct = con.execute("SELECT count(*), count(DISTINCT accident_no) FROM node").fetchone()
    assert n == n_distinct
    conflicts = con.execute(
        """
        SELECT trim(r.ACCIDENT_NO), list(DISTINCT r.DEG_URBAN_NAME), any_value(n.deg_urban_name)
        FROM raw_node r JOIN node n ON n.accident_no = trim(r.ACCIDENT_NO)
        GROUP BY 1 HAVING count(DISTINCT r.DEG_URBAN_NAME) > 1
        """
    ).fetchall()
    assert conflicts, "fake data should contain conflicting node rows"
    for _, raw_classes, chosen in conflicts:
        assert chosen == min(raw_classes, key=URBAN_RANK.get)


def test_real_value_formats(db_path):
    con = duckdb.connect(str(db_path), read_only=True)
    # 'HH:MM:SS' times give an hour for every crash; zero-padded codes parse
    assert con.execute("SELECT count(*) FROM accident WHERE hour IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM vehicle WHERE vehicle_type IS NULL").fetchone()[0] == 0
    # real age bands 16-17 and 18-21 both count as young drivers
    young = con.execute("SELECT count(*) FROM model_table WHERE has_young_driver = 1").fetchone()[0]
    assert young > 0


def test_optional_desc_columns_fall_back_to_lookups(db_path):
    con = duckdb.connect(str(db_path), read_only=True)
    # fake data has no ROAD_GEOMETRY_DESC column, so the lookup table must fill it
    missing = con.execute(
        "SELECT count(*) FROM accident WHERE road_geometry_desc IS NULL"
    ).fetchone()[0]
    assert missing == 0


@pytest.mark.parametrize("raw", ["2019-03-14", "14/03/2019", "20190314"])
def test_date_formats_parse(raw):
    con = duckdb.connect()
    d = con.execute(
        """SELECT COALESCE(try_strptime(?, '%Y-%m-%d'), try_strptime(?, '%d/%m/%Y'),
                           try_strptime(?, '%Y%m%d'))::DATE""",
        [raw, raw, raw],
    ).fetchone()[0]
    assert str(d) == "2019-03-14"
