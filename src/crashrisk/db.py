"""Build the DuckDB database from the raw CSVs.

Steps:
1. Check that each required CSV exists and has the columns we need.
2. Load each CSV as an all-text `raw_<table>` table with normalised column
   names. Nothing is lost or guessed at this stage.
3. Run the SQL files in sql/build/ in order. They create lookup tables,
   typed and cleaned tables, and the one-row-per-crash `model_table`.

Keeping the raw tables as text and doing all typing in SQL means every
cleaning decision is visible in version-controlled SQL files.
"""

from __future__ import annotations

import re
from pathlib import Path

import duckdb

from crashrisk import config


def normalise_name(name: str) -> str:
    """'Accident No ' -> 'ACCIDENT_NO'."""
    name = re.sub(r"[\s\-]+", "_", name.strip().strip('"').upper())
    return re.sub(r"[^A-Z0-9_]", "", name)


def read_header(csv_path: Path) -> list[str]:
    con = duckdb.connect()
    try:
        rel = con.sql(
            "SELECT * FROM read_csv(?, all_varchar = true, header = true) LIMIT 0",
            params=[str(csv_path)],
        )
        return [normalise_name(c) for c in rel.columns]
    finally:
        con.close()


def check_schema(raw_dir: Path = config.RAW_DIR) -> dict[str, list[str]]:
    """Return {table: [missing columns or 'FILE MISSING']} for every problem found."""
    problems: dict[str, list[str]] = {}
    for table, required in config.REQUIRED_COLUMNS.items():
        path = raw_dir / f"{table}.csv"
        if not path.exists():
            problems[table] = ["FILE MISSING"]
            continue
        header = set(read_header(path))
        missing = [c for c in required if c not in header]
        if missing:
            problems[table] = missing
    return problems


def _load_raw_table(con: duckdb.DuckDBPyConnection, table: str, csv_path: Path) -> int:
    raw_cols = con.sql(
        "SELECT * FROM read_csv(?, all_varchar = true, header = true) LIMIT 0",
        params=[str(csv_path)],
    ).columns
    select_list = ", ".join(f'"{c}" AS {normalise_name(c)}' for c in raw_cols)
    # Paths can't be bound as parameters in CREATE TABLE AS, so escape quotes.
    path_sql = str(csv_path).replace("'", "''")
    con.execute(
        f"CREATE OR REPLACE TABLE raw_{table} AS "
        f"SELECT {select_list} FROM read_csv('{path_sql}', all_varchar = true, header = true)"
    )
    return con.execute(f"SELECT count(*) FROM raw_{table}").fetchone()[0]


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    con.execute(path.read_text())


def build_database(
    raw_dir: Path = config.RAW_DIR,
    db_path: Path = config.DB_PATH,
    build_sql_dir: Path = config.BUILD_SQL_DIR,
    verbose: bool = True,
) -> Path:
    problems = check_schema(raw_dir)
    if problems:
        lines = "\n".join(f"  {t}: {', '.join(cols)}" for t, cols in problems.items())
        raise SystemExit(
            f"Schema check failed for files in {raw_dir}:\n{lines}\n"
            "Run `crashrisk download` first, or update REQUIRED_COLUMNS in config.py "
            "if the publisher renamed a column."
        )

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    con = duckdb.connect(str(db_path))
    try:
        for csv_path in sorted(raw_dir.glob("*.csv")):
            table = csv_path.stem
            n = _load_raw_table(con, table, csv_path)
            if verbose:
                print(f"  raw_{table:<20} {n:>10,} rows")

        for table, cols in config.OPTIONAL_COLUMNS.items():
            for col in cols:
                con.execute(f"ALTER TABLE raw_{table} ADD COLUMN IF NOT EXISTS {col} VARCHAR")

        for sql_path in sorted(build_sql_dir.glob("*.sql")):
            if verbose:
                print(f"  running {sql_path.relative_to(build_sql_dir.parent.parent)}")
            run_sql_file(con, sql_path)

        if verbose:
            n = con.execute("SELECT count(*) FROM model_table").fetchone()[0]
            print(f"  model_table: {n:,} crashes ready for modelling")
    finally:
        con.close()
    return db_path


def connect(db_path: Path = config.DB_PATH, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    if not db_path.exists():
        raise SystemExit(f"{db_path} not found. Run `crashrisk build-db` first.")
    return duckdb.connect(str(db_path), read_only=read_only)
