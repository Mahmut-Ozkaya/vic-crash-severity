"""Command-line entry point: `crashrisk <command>` (or `python -m crashrisk <command>`).

Typical first run:
    crashrisk demo        # whole pipeline on synthetic data, no download needed
    crashrisk download    # fetch the 6 real CSVs the pipeline uses (~172 MB)
    crashrisk build-db    # load + clean into DuckDB
    crashrisk train       # fit and evaluate models
    crashrisk export      # CSVs for Power BI / Tableau
"""

from __future__ import annotations

import argparse
from pathlib import Path

from crashrisk import config


def cmd_download(args) -> None:
    from crashrisk.download import download_all

    print(f"Downloading to {config.RAW_DIR}")
    download_all(tables=args.tables, force=args.force)


def cmd_check(args) -> None:
    from crashrisk.db import check_schema

    problems = check_schema(Path(args.raw_dir))
    if not problems:
        print("Schema OK: every required file and column is present.")
        return
    for table, cols in problems.items():
        print(f"  {table}: {', '.join(cols)}")
    raise SystemExit(1)


def cmd_build_db(args) -> None:
    from crashrisk.db import build_database

    print(f"Building {args.db} from {args.raw_dir}")
    build_database(Path(args.raw_dir), Path(args.db))


def cmd_train(args) -> None:
    from crashrisk.train import train

    sets = list(config.FEATURE_SETS) if args.all_feature_sets else [args.feature_set]
    for fs in sets:
        print(f"\nTraining on feature set: {fs}")
        train(feature_set=fs, db_path=Path(args.db), quick=args.quick)


def cmd_query(args) -> None:
    import pandas as pd

    from crashrisk.query import list_queries, resolve_query, run_query

    if not args.name:
        for q in list_queries():
            print(f"  {q.name}")
        return
    path = resolve_query(args.name)
    df = run_query(path, Path(args.db))
    with pd.option_context("display.max_rows", 60, "display.width", 160):
        print(df)
    if args.csv:
        df.to_csv(args.csv, index=False)
        print(f"Saved {args.csv}")


def cmd_export(args) -> None:
    from crashrisk.query import export_all

    for p in export_all(Path(args.db)):
        print(f"  wrote {p}")


def cmd_fake_data(args) -> None:
    from crashrisk.fake_data import make_fake_data

    out = make_fake_data(Path(args.out), n_crashes=args.n)
    print(f"Synthetic CSVs written to {out}. Don't report results from these!")


def cmd_demo(args) -> None:
    """End-to-end smoke test on synthetic data, kept apart from real outputs."""
    from crashrisk.db import build_database
    from crashrisk.fake_data import make_fake_data
    from crashrisk.train import train

    demo_db = config.PROCESSED_DIR / "demo.duckdb"
    demo_reports = config.REPORTS_DIR / "demo"
    make_fake_data(config.FAKE_DIR, n_crashes=args.n)
    build_database(config.FAKE_DIR, demo_db)
    train(db_path=demo_db, reports_dir=demo_reports, models_dir=config.MODELS_DIR / "demo", quick=True)
    print(f"\nDemo finished. Outputs (synthetic, not real findings) in {demo_reports}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="crashrisk", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("download", help="download the real crash CSVs")
    p.add_argument("--tables", nargs="*", choices=list(config.SOURCES),
                   help="tables to fetch (default: the 6 the pipeline uses)")
    p.add_argument("--force", action="store_true", help="re-download existing files")
    p.set_defaults(func=cmd_download)

    p = sub.add_parser("check", help="check the raw CSVs have the columns we need")
    p.add_argument("--raw-dir", default=str(config.RAW_DIR))
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build-db", help="load and clean the CSVs into DuckDB")
    p.add_argument("--raw-dir", default=str(config.RAW_DIR))
    p.add_argument("--db", default=str(config.DB_PATH))
    p.set_defaults(func=cmd_build_db)

    p = sub.add_parser("train", help="train and evaluate models")
    p.add_argument("--feature-set", default=config.DEFAULT_FEATURE_SET, choices=list(config.FEATURE_SETS))
    p.add_argument("--all-feature-sets", action="store_true", help="train every feature set")
    p.add_argument("--quick", action="store_true", help="fewer iterations (for a fast check)")
    p.add_argument("--db", default=str(config.DB_PATH))
    p.set_defaults(func=cmd_train)

    p = sub.add_parser("query", help="run an analysis query, e.g. `crashrisk query 03`")
    p.add_argument("name", nargs="?", help="file name or numeric prefix; omit to list queries")
    p.add_argument("--csv", help="also save the result to this CSV path")
    p.add_argument("--db", default=str(config.DB_PATH))
    p.set_defaults(func=cmd_query)

    p = sub.add_parser("export", help="export CSV extracts for Power BI / Tableau")
    p.add_argument("--db", default=str(config.DB_PATH))
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("fake-data", help="write synthetic CSVs (for testing only)")
    p.add_argument("--out", default=str(config.FAKE_DIR))
    p.add_argument("--n", type=int, default=4000)
    p.set_defaults(func=cmd_fake_data)

    p = sub.add_parser("demo", help="run the whole pipeline on synthetic data")
    p.add_argument("--n", type=int, default=6000)
    p.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
