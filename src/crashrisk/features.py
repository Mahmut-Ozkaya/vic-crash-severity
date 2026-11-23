"""Turn the model table into feature matrices and a temporal train/valid/test split."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from crashrisk import config, db


def load_model_table(db_path: Path = config.DB_PATH) -> pd.DataFrame:
    con = db.connect(db_path)
    try:
        return con.sql("SELECT * FROM model_table").df()
    finally:
        con.close()


def feature_columns(feature_set: str = config.DEFAULT_FEATURE_SET) -> dict[str, list[str]]:
    """Return {'numeric': [...], 'binary': [...], 'categorical': [...]} and refuse
    to proceed if a leakage column has sneaked into the feature list."""
    if feature_set not in config.FEATURE_SETS:
        raise ValueError(
            f"Unknown feature set {feature_set!r}; choose from {list(config.FEATURE_SETS)}"
        )
    cols = config.FEATURE_SETS[feature_set]
    leaked = {c.lower() for c in all_features(cols)} & config.LEAKAGE_COLUMNS
    if leaked:
        raise ValueError(f"Leakage: these columns must never be features: {sorted(leaked)}")
    return cols


def all_features(cols: dict[str, list[str]]) -> list[str]:
    return cols["numeric"] + cols["binary"] + cols["categorical"]


def prepare_X(df: pd.DataFrame, cols: dict[str, list[str]]) -> pd.DataFrame:
    """Select feature columns and give each group a consistent dtype."""
    missing = [c for c in all_features(cols) if c not in df.columns]
    if missing:
        raise KeyError(f"model_table is missing feature columns: {missing}")

    X = pd.DataFrame(index=df.index)
    for c in cols["numeric"]:
        X[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")
    for c in cols["binary"]:
        X[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype("int64")
    for c in cols["categorical"]:
        X[c] = df[c].astype("object").where(df[c].notna(), "Unknown").astype(str).astype("object")
    return X


def temporal_split(
    df: pd.DataFrame, split_years: dict[str, tuple[int | None, int | None]] = config.SPLIT_YEARS
) -> dict[str, pd.DataFrame]:
    """Split by crash year, e.g. train <= 2020, valid 2021-22, test >= 2023."""
    parts = {}
    for name, (lo, hi) in split_years.items():
        mask = pd.Series(True, index=df.index)
        if lo is not None:
            mask &= df["year"] >= lo
        if hi is not None:
            mask &= df["year"] <= hi
        parts[name] = df.loc[mask]

    seen: set = set()
    for name, part in parts.items():
        overlap = seen & set(part.index)
        if overlap:
            raise ValueError(f"Split '{name}' overlaps an earlier split ({len(overlap)} rows)")
        seen |= set(part.index)
    return parts


def make_xy(
    df: pd.DataFrame, feature_set: str = config.DEFAULT_FEATURE_SET
) -> dict[str, tuple[pd.DataFrame, pd.Series]]:
    cols = feature_columns(feature_set)
    out = {}
    for name, part in temporal_split(df).items():
        if part.empty:
            raise ValueError(
                f"Split '{name}' is empty. Check SPLIT_YEARS in config.py against the "
                f"years in your data ({int(df['year'].min())}-{int(df['year'].max())})."
            )
        out[name] = (prepare_X(part, cols), part[config.TARGET].astype(int))
    return out
