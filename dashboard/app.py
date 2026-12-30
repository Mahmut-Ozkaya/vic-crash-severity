"""Interactive dashboard for the crash database.

Run:  streamlit run dashboard/app.py
Try it on synthetic data first:  CRASHRISK_DB=data/processed/demo.duckdb streamlit run dashboard/app.py
(On Windows PowerShell:  $env:CRASHRISK_DB="data/processed/demo.duckdb"; streamlit run dashboard/app.py)
"""

from __future__ import annotations

import os
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

from crashrisk import config

DB = Path(os.environ.get("CRASHRISK_DB", config.DB_PATH))
if not DB.is_absolute():
    DB = config.PROJECT_ROOT / DB
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ROAD_USER_FILTERS = {
    "Any": None,
    "Pedestrian": "has_pedestrian",
    "Motorcycle": "has_motorcycle",
    "Bicycle": "has_bicycle",
    "Heavy vehicle": "has_heavy_vehicle",
}

# Severity is ordered, so worse outcomes get darker colours.
SEVERITY_ORDER = ["Fatal", "Serious injury", "Other injury"]
SEVERITY_COLOURS = ["#b2182b", "#ef8a62", "#8fa3b5"]
MIN_CRASHES = 50  # hide bars based on too few crashes to give a reliable rate

st.set_page_config(page_title="Victorian road crash severity", layout="wide")


@st.cache_data
def load(db_path: str) -> pd.DataFrame:
    con = duckdb.connect(db_path, read_only=True)
    try:
        df = con.sql(
            """
            SELECT accident_date, year, hour, severity_desc, serious, speed_zone_label,
                   light_condition_desc, deg_urban_name, lga_name, latitude, longitude,
                   has_pedestrian, has_motorcycle, has_bicycle, has_heavy_vehicle
            FROM model_table
            """
        ).df()
    finally:
        con.close()
    df["speed_zone_label"] = df["speed_zone_label"].str.lstrip("0")  # "050 km/h" -> "50 km/h"
    df["day_name"] = pd.to_datetime(df["accident_date"]).dt.day_name()
    return df


def rate_chart(df: pd.DataFrame, col: str, title: str, sort: str | list[str] = "-x") -> alt.Chart:
    g = df.groupby(col, as_index=False).agg(crashes=("serious", "size"), rate=("serious", "mean"))
    g = g[g["crashes"] >= MIN_CRASHES]
    return (
        alt.Chart(g, title=title)
        .mark_bar()
        .encode(
            x=alt.X("rate:Q", title="% fatal or serious", axis=alt.Axis(format="%")),
            y=alt.Y(f"{col}:N", sort=sort, title=None, axis=alt.Axis(labelLimit=250)),
            tooltip=[col, alt.Tooltip("rate:Q", format=".1%"), alt.Tooltip("crashes:Q", format=",")],
        )
    )


if not DB.exists():
    st.error(f"Database not found at {DB}. Run `crashrisk build-db` (or `crashrisk demo`) first.")
    st.stop()

df = load(str(DB))

# ---- sidebar filters --------------------------------------------------------
st.sidebar.header("Filters")
y_min, y_max = int(df["year"].min()), int(df["year"].max())
# Start on complete years only: years after the test split are partial.
last_full = min(y_max, config.SPLIT_YEARS["test"][1] or y_max)
years = st.sidebar.slider("Years", y_min, y_max, (y_min, max(y_min, last_full)))
areas = st.sidebar.multiselect("Area type", sorted(df["deg_urban_name"].dropna().unique()))
# Numeric order (30, 40, ... 110), then the non-numeric labels.
zone_order = sorted(
    df["speed_zone_label"].dropna().unique(),
    key=lambda z: (0, int(z.split()[0]), z) if z[0].isdigit() else (1, 0, z),
)
zones = st.sidebar.multiselect("Speed zone", zone_order)
involving = st.sidebar.radio("Crashes involving", list(ROAD_USER_FILTERS))

f = df[df["year"].between(*years)]
if areas:
    f = f[f["deg_urban_name"].isin(areas)]
if zones:
    f = f[f["speed_zone_label"].isin(zones)]
if ROAD_USER_FILTERS[involving]:
    f = f[f[ROAD_USER_FILTERS[involving]] == 1]

# ---- header + KPIs ----------------------------------------------------------
st.title("What makes a Victorian road crash serious?")
st.caption(
    "Injury crashes reported to Victoria Police. "
    "Source: Victoria Road Crash Data, Department of Transport and Planning (CC BY 4.0)."
)
if f.empty:
    st.warning("No crashes match these filters.")
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Injury crashes", f"{len(f):,}")
k2.metric("Fatal or serious", f"{int(f['serious'].sum()):,}")
k3.metric("% fatal or serious", f"{f['serious'].mean():.1%}")
k4.metric("Fatal crashes", f"{int((f['severity_desc'] == 'Fatal').sum()):,}")

# ---- trend ------------------------------------------------------------------
trend = f.groupby(["year", "severity_desc"], as_index=False).size()
trend["stack"] = trend["severity_desc"].map({s: i for i, s in enumerate(SEVERITY_ORDER)})
st.altair_chart(
    alt.Chart(trend, title="Injury crashes per year by severity")
    .mark_bar()
    .encode(
        x=alt.X("year:O", title=None),
        y=alt.Y("size:Q", title="Crashes"),
        color=alt.Color("severity_desc:N", title="Severity",
                        sort=SEVERITY_ORDER,
                        scale=alt.Scale(domain=SEVERITY_ORDER, range=SEVERITY_COLOURS)),
        order=alt.Order("stack:Q"),
        tooltip=["year", "severity_desc", alt.Tooltip("size:Q", format=",")],
    ),
    width="stretch",
)

# ---- when -------------------------------------------------------------------
heat = (
    f.dropna(subset=["hour"])
    .groupby(["day_name", "hour"], as_index=False)
    .agg(crashes=("serious", "size"), rate=("serious", "mean"))
)
st.altair_chart(
    alt.Chart(heat, title="When are crashes most likely to be serious?")
    .mark_rect()
    .encode(
        x=alt.X("hour:O", title="Hour of day"),
        y=alt.Y("day_name:N", sort=DAYS, title=None),
        color=alt.Color("rate:Q", title="% serious", scale=alt.Scale(scheme="orangered"),
                        legend=alt.Legend(format="%")),
        tooltip=["day_name", "hour", alt.Tooltip("rate:Q", format=".1%"), alt.Tooltip("crashes:Q", format=",")],
    ),
    width="stretch",
)

# ---- conditions -------------------------------------------------------------
c1, c2 = st.columns(2)
c1.altair_chart(rate_chart(f, "speed_zone_label", "By speed zone", sort=zone_order), width="stretch")
c2.altair_chart(rate_chart(f, "light_condition_desc", "By light condition"), width="stretch")

# ---- where ------------------------------------------------------------------
st.subheader("Where fatal and serious crashes happened")
pts = f.loc[f["serious"] == 1, ["latitude", "longitude"]].dropna()
if len(pts) > 20_000:
    pts = pts.sample(20_000, random_state=0)
st.map(pts, size=20, zoom=6, color="#e4572e40")

with st.expander("Top LGAs by fatal/serious crashes"):
    top = (
        f.groupby("lga_name", as_index=False)
        .agg(fatal_or_serious=("serious", "sum"), crashes=("serious", "size"))
        .sort_values("fatal_or_serious", ascending=False)
        .head(20)
    )
    st.dataframe(top, hide_index=True, width="stretch")
