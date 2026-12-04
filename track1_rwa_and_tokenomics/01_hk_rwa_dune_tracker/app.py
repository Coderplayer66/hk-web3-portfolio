"""Interactive Streamlit Companion Dashboard for Hong Kong RWA Tokenization Tracker."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from scripts.fetch_rwa_metrics import analyze_rwa_metrics, fetch_live_rwa_data, generate_demo_rwa_data

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SQL_DIR = BASE_DIR / "sql"

st.set_page_config(
    page_title="HK RWA Tokenization Tracker",
    page_icon="🏛️",
    layout="wide",
)

st.title("🏛️ Hong Kong RWA Tokenization Tracker")
st.caption(
    "Companion Python/Streamlit explorer paired with DuneSQL queries for tracking "
    "institutional RWA protocols (Ondo, Centrifuge, Maple, OpenEden, Backed)."
)

with st.sidebar:
    st.header("Data Controls")
    mode = st.radio(
        "Data Source",
        options=["Cached / Live DefiLlama", "Demo Synthetic Mode"],
        index=0,
    )
    lookback = st.slider("Lookback Window (Days)", min_value=30, max_value=365, value=180, step=30)
    refresh_live = st.button("Fetch Live DefiLlama Data")


@st.cache_data(ttl=1800)
def load_cached_or_demo(use_demo: bool, days: int) -> tuple[pd.DataFrame, bool]:
    if use_demo:
        return generate_demo_rwa_data(days=days), True
    csv_path = DATA_DIR / "rwa_tvl_timeseries.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        kpi_path = DATA_DIR / "rwa_kpis.json"
        is_demo = False
        if kpi_path.exists():
            is_demo = json.loads(kpi_path.read_text(encoding="utf-8")).get("data_mode") == "DEMO_SYNTHETIC"
        return df, is_demo
    return generate_demo_rwa_data(days=days), True


if refresh_live:
    try:
        raw_df = fetch_live_rwa_data(days=lookback)
        is_demo_flag = False
        st.success("Fetched live protocol TVL from DefiLlama API.")
    except Exception as exc:
        st.warning(f"Live API fetch failed ({exc}). Falling back to synthetic demo data.")
        raw_df = generate_demo_rwa_data(days=lookback)
        is_demo_flag = True
else:
    raw_df, is_demo_flag = load_cached_or_demo(mode == "Demo Synthetic Mode", lookback)

raw_df["date"] = pd.to_datetime(raw_df["date"])
cutoff = raw_df["date"].max() - pd.Timedelta(days=lookback)
filtered_df = raw_df[raw_df["date"] >= cutoff].copy()

result = analyze_rwa_metrics(filtered_df, is_demo=is_demo_flag)

if result.is_demo:
    st.info("Currently displaying **synthetic demo data**. Click **Fetch Live DefiLlama Data** in the sidebar when online.")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Tracked RWA TVL", f"${result.kpis['total_tracked_tvl_usd'] / 1e9:,.2f}B")
col2.metric("Tracked Protocols", str(result.kpis["tracked_protocols"]))
col3.metric("Treasury Vertical Share", f"{result.kpis['tokenized_treasuries_share_pct']:.1f}%")
col4.metric("Leading Protocol", f"{result.kpis['top_protocol']} ({result.kpis['top_protocol_share_pct']:.1f}%)")

st.subheader("Protocol TVL Over Time (USD)")
pivot = filtered_df.pivot_table(index="date", columns="protocol", values="tvl_usd", aggfunc="last").ffill().fillna(0)
st.area_chart(pivot)

st.subheader("Protocol Breakdown & Growth Metrics")
st.dataframe(result.summary_table, use_container_width=True)

st.subheader("Included DuneSQL Queries")
sql_files = sorted(SQL_DIR.glob("*.sql"))
if sql_files:
    selected_sql = st.selectbox("Inspect DuneSQL Query", [p.name for p in sql_files])
    st.code((SQL_DIR / selected_sql).read_text(encoding="utf-8"), language="sql")
