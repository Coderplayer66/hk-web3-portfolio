"""Interactive Streamlit Dashboard for TokenSim — Multi-Token (`ARB` & `ONDO`) Engine."""

from __future__ import annotations

import numpy as np
import streamlit as st

from tokensim.analytics import (
    compute_unlock_event_study,
    fetch_market_history,
    generate_daily_series_from_mc_path,
)
from tokensim.model import TOKEN_SPECS, SimulationConfig
from tokensim.scenarios import (
    SCENARIO_PRESETS,
    compare_arb_vs_ondo,
    compare_scenarios,
    get_scenario_config,
    run_monte_carlo,
)

st.set_page_config(
    page_title="TokenSim — Multi-Token Tokenomics Engine",
    page_icon="🪙",
    layout="wide",
)

st.title("🪙 TokenSim — Token Economics & Unlock Stress-Test Engine")
st.caption(
    "Comparing supply schedules, differential insider vs. DAO sell overhang, ETH-relative unlock "
    "backtests, and Monte Carlo price absorption across Arbitrum (ARB) and Ondo Finance (ONDO)."
)

with st.sidebar:
    st.header("Token & Scenario Controls")
    token_symbol = st.selectbox("Target Token", list(TOKEN_SPECS.keys()), index=0)
    preset = st.selectbox("Scenario Preset", list(SCENARIO_PRESETS.keys()), index=0)
    preset_cfg = get_scenario_config(preset, token_symbol=token_symbol)

    dao_spend = st.slider("DAO Treasury Annual Spend (%)", 0.0, 20.0, float(preset_cfg.dao_annual_spend_pct * 100), 1.0) / 100.0
    staking_lock = st.slider("Staking Lock-Up (% of Circulating)", 0.0, 60.0, float(preset_cfg.staking_lockup_pct * 100), 2.0) / 100.0
    gov_escrow = st.slider("Governance Escrow (% of Circulating)", 0.0, 30.0, float(preset_cfg.governance_escrow_pct * 100), 2.0) / 100.0
    insider_weight = st.slider("Insider Unlock Spot Sell Weight", 0.1, 1.0, float(preset_cfg.insider_sell_weight), 0.05)
    dao_weight = st.slider("DAO / Ecosystem Grant Sell Weight", 0.0, 1.0, float(preset_cfg.dao_grant_sell_weight), 0.05)
    demand_growth = st.slider("Monthly Organic Demand Drift (%)", -5.0, 8.0, float(preset_cfg.monthly_demand_growth * 100), 0.5) / 100.0
    volatility = st.slider("Monthly Volatility (%)", 5.0, 35.0, float(preset_cfg.monthly_volatility * 100), 1.0) / 100.0
    n_paths = st.slider("Monte Carlo Paths", 100, 1000, 400, 100)

spec = TOKEN_SPECS[token_symbol]
custom_cfg = SimulationConfig(
    token_symbol=token_symbol,
    horizon_months=48,
    dao_annual_spend_pct=dao_spend,
    staking_lockup_pct=staking_lock,
    governance_escrow_pct=gov_escrow,
    initial_price_usd=spec.default_initial_price_usd,
    monthly_demand_growth=demand_growth,
    monthly_volatility=volatility,
    sell_pressure_sensitivity=preset_cfg.sell_pressure_sensitivity,
    insider_sell_weight=insider_weight,
    dao_grant_sell_weight=dao_weight,
    seed=42,
)

summary_df, paths = run_monte_carlo(custom_cfg, n_paths=n_paths)
terminal_prices = paths[:, -1]

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"{token_symbol} Max Supply", f"{spec.total_supply / 1e9:.1f}B")
c2.metric("Month-48 Circulating", f"{summary_df['circulating_supply'].iloc[-1] / 1e9:.2f}B ({summary_df['circulating_pct'].iloc[-1]:.1f}%)")
c3.metric("M12 Weighted Overhang", f"{summary_df.loc[summary_df['month_idx'] == 12, 'weighted_sell_overhang_pct'].iloc[0]:.1f}%")
c4.metric("Median Terminal Price (M48)", f"${np.percentile(terminal_prices, 50):.2f}")

tab1, tab2, tab3, tab4 = st.tabs([
    "Supply & Overhang",
    "Monte Carlo Absorption",
    "ARB vs. ONDO Comparison",
    "ETH-Beta Unlock Backtest",
])

with tab1:
    st.subheader(f"{spec.name} Cumulative Circulating Supply by Cohort (Billions)")
    supply_chart = summary_df.set_index("date")[
        ["cum_airdrop", "cum_team", "cum_investors", "cum_foundation", "cum_dao_spent"]
    ] / 1e9
    st.area_chart(supply_chart)

    st.subheader("Raw vs. Differential Weighted Unlock Overhang (% of Liquid Float)")
    overhang_chart = summary_df[summary_df["month_idx"] >= 1].set_index("date")[
        ["unlock_overhang_pct", "weighted_sell_overhang_pct"]
    ]
    st.line_chart(overhang_chart)

with tab2:
    st.subheader("Simulated Price Trajectory Percentiles (USD)")
    mc_chart = summary_df.set_index("date")[["mc_p10", "mc_p50", "mc_p90", "baseline_price_usd"]]
    st.line_chart(mc_chart)

    st.subheader(f"{token_symbol} Stress Test Across 4 Regimes")
    st.dataframe(compare_scenarios(n_paths=300, token_symbol=token_symbol), use_container_width=True)

with tab3:
    st.subheader("L2 Linear Vesting (ARB) vs. RWA Annual Step Cliffs (ONDO)")
    st.dataframe(compare_arb_vs_ondo(n_paths=300), use_container_width=True)

with tab4:
    st.subheader("14-Day Unlock Event Study (Raw & ETH-Relative Excess Return)")
    use_live_cg = st.checkbox("Fetch Live Token + ETH Benchmark History (Binance Public / CoinGecko)", value=False)
    if use_live_cg:
        try:
            tok_df = fetch_market_history(spec.symbol, start_date=spec.tge_date.strftime("%Y-%m-%d"))
            eth_df = fetch_market_history("ETH", start_date=spec.tge_date.strftime("%Y-%m-%d"))
            study, events_df = compute_unlock_event_study(tok_df, summary_df, forward_days=14, benchmark_df=eth_df)
            st.success(f"Computed ETH-adjusted event study from live {token_symbol} & ETH market history.")
            st.json(study)
            st.dataframe(events_df, use_container_width=True)
        except Exception as exc:
            st.warning(f"Live CoinGecko fetch failed ({exc}). Displaying synthetic path check.")
            sim_daily = generate_daily_series_from_mc_path(summary_df["date"], summary_df["mc_p50"].values, seed=101)
            eth_daily = generate_daily_series_from_mc_path(summary_df["date"], summary_df["baseline_price_usd"].values, seed=202)
            study, events_df = compute_unlock_event_study(sim_daily, summary_df, forward_days=14, benchmark_df=eth_daily)
            st.json(study)
            st.dataframe(events_df.head(15), use_container_width=True)
    else:
        sim_daily = generate_daily_series_from_mc_path(summary_df["date"], summary_df["mc_p50"].values, seed=101)
        eth_daily = generate_daily_series_from_mc_path(summary_df["date"], summary_df["baseline_price_usd"].values, seed=202)
        study, events_df = compute_unlock_event_study(sim_daily, summary_df, forward_days=14, benchmark_df=eth_daily)
        st.json(study)
        st.dataframe(events_df.head(15), use_container_width=True)
