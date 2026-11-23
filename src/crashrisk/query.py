"""Run the SQL analysis queries in sql/analysis/ and export results."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from crashrisk import config, db


def list_queries(sql_dir: Path = config.ANALYSIS_SQL_DIR) -> list[Path]:
    return sorted(sql_dir.glob("*.sql"))


def resolve_query(name_or_path: str, sql_dir: Path = config.ANALYSIS_SQL_DIR) -> Path:
    """Accept a path, a file name, or a prefix like '03'."""
    p = Path(name_or_path)
    if p.exists():
        return p
    matches = [q for q in list_queries(sql_dir) if q.name.startswith(name_or_path) or q.stem == name_or_path]
    if len(matches) != 1:
        options = ", ".join(q.name for q in list_queries(sql_dir))
        raise SystemExit(f"Couldn't uniquely match {name_or_path!r}. Options: {options}")
    return matches[0]


def run_query(sql: str | Path, db_path: Path = config.DB_PATH) -> pd.DataFrame:
    """Run a SQL string or .sql file against the crash database."""
    text = Path(sql).read_text() if isinstance(sql, Path) else sql
    con = db.connect(db_path)
    try:
        return con.sql(text).df()
    finally:
        con.close()


def export_all(
    db_path: Path = config.DB_PATH,
    out_dir: Path = config.EXPORTS_DIR,
    sql_dir: Path = config.ANALYSIS_SQL_DIR,
) -> list[Path]:
    """Write every analysis query plus a slim crash-level table to CSV, ready to
    load into Power BI or Tableau."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for q in list_queries(sql_dir):
        path = out_dir / f"{q.stem}.csv"
        run_query(q, db_path).to_csv(path, index=False)
        written.append(path)

    crashes = run_query(
        """
        SELECT accident_no, accident_date, year, dayname(accident_date) AS day_name,
               hour, time_of_day, severity_desc, serious,
               speed_zone_label, light_condition_desc, road_geometry_desc, node_type,
               deg_urban_name, lga_name, latitude, longitude, has_pedestrian, has_bicycle,
               has_motorcycle, has_heavy_vehicle, surface_not_dry, raining
        FROM model_table
        """,
        db_path,
    )
    path = out_dir / "crashes.csv"
    crashes.to_csv(path, index=False)
    written.append(path)
    return written
