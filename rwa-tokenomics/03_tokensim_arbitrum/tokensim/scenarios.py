"""Scenario presets, differential Monte Carlo engine, and cross-token comparison."""

from __future__ import annotations

from dataclasses import replace
import numpy as np
import pandas as pd

from tokensim.model import (
    TOKEN_SPECS,
    SimulationConfig,
    apply_demand_and_lockup_dynamics,
    build_monthly_vesting_schedule,
)

SCENARIO_PRESETS: dict[str, dict[str, float]] = {
    "Base Case (Balanced Adoption)": {
        "dao_annual_spend_pct": 0.05,
        "staking_lockup_pct": 0.22,
        "governance_escrow_pct": 0.10,
        "monthly_demand_growth": 0.015,
        "monthly_volatility": 0.14,
        "sell_pressure_sensitivity": 0.65,
        "insider_sell_weight": 0.70,
        "dao_grant_sell_weight": 0.30,
    },
    "Bull Market (High Fee Demand & Staking)": {
        "dao_annual_spend_pct": 0.06,
        "staking_lockup_pct": 0.35,
        "governance_escrow_pct": 0.15,
        "monthly_demand_growth": 0.045,
        "monthly_volatility": 0.18,
        "sell_pressure_sensitivity": 0.45,
        "insider_sell_weight": 0.55,
        "dao_grant_sell_weight": 0.20,
    },
    "Bear / Risk-Off (Low Absorption & Heavy Unlocks)": {
        "dao_annual_spend_pct": 0.08,
        "staking_lockup_pct": 0.10,
        "governance_escrow_pct": 0.05,
        "monthly_demand_growth": -0.012,
        "monthly_volatility": 0.20,
        "sell_pressure_sensitivity": 0.85,
        "insider_sell_weight": 0.85,
        "dao_grant_sell_weight": 0.45,
    },
    "Black Swan (Liquidity Shock + Cliff Overhang)": {
        "dao_annual_spend_pct": 0.10,
        "staking_lockup_pct": 0.05,
        "governance_escrow_pct": 0.02,
        "monthly_demand_growth": -0.030,
        "monthly_volatility": 0.28,
        "sell_pressure_sensitivity": 1.05,
        "insider_sell_weight": 0.95,
        "dao_grant_sell_weight": 0.55,
    },
}


def get_scenario_config(
    name: str,
    base: SimulationConfig | None = None,
    token_symbol: str | None = None,
) -> SimulationConfig:
    """Return a SimulationConfig populated with a named scenario preset."""
    if name not in SCENARIO_PRESETS:
        raise KeyError(f"Unknown scenario '{name}'. Choose from {list(SCENARIO_PRESETS)}")
    cfg = base or SimulationConfig()
    if token_symbol:
        sym = token_symbol.upper()
        cfg = replace(cfg, token_symbol=sym, initial_price_usd=TOKEN_SPECS[sym].default_initial_price_usd)
    return replace(cfg, **SCENARIO_PRESETS[name])


def run_monte_carlo(
    config: SimulationConfig,
    n_paths: int = 500,
) -> tuple[pd.DataFrame, np.ndarray]:
    """Run vectorized GBM Monte Carlo adjusted for differential unlock sell pressure."""
    if n_paths < 10:
        raise ValueError("n_paths must be >= 10")

    schedule = build_monthly_vesting_schedule(
        horizon_months=config.horizon_months,
        dao_annual_spend_pct=config.dao_annual_spend_pct,
        token_symbol=config.token_symbol,
    )
    enriched = apply_demand_and_lockup_dynamics(schedule, config)

    n_steps = len(enriched)
    rng = np.random.default_rng(config.seed)
    paths = np.zeros((n_paths, n_steps), dtype=float)
    paths[:, 0] = config.initial_price_usd

    sigma = config.monthly_volatility
    for t in range(1, n_steps):
        weighted_dilution = float(enriched.loc[t, "weighted_sell_overhang_pct"]) / 100.0
        dilution_drag = config.sell_pressure_sensitivity * 0.65 * float(np.log1p(weighted_dilution))
        drift = config.monthly_demand_growth - dilution_drag
        shocks = rng.normal(loc=drift - 0.5 * (sigma ** 2), scale=sigma, size=n_paths)
        paths[:, t] = np.maximum(0.01, paths[:, t - 1] * np.exp(shocks))

    summary = enriched.copy()
    summary["mc_p10"] = np.percentile(paths, 10, axis=0)
    summary["mc_p25"] = np.percentile(paths, 25, axis=0)
    summary["mc_p50"] = np.percentile(paths, 50, axis=0)
    summary["mc_p75"] = np.percentile(paths, 75, axis=0)
    summary["mc_p90"] = np.percentile(paths, 90, axis=0)
    summary["mc_mean"] = np.mean(paths, axis=0)
    return summary, paths


def compare_scenarios(
    scenario_names: list[str] | None = None,
    n_paths: int = 400,
    token_symbol: str = "ARB",
) -> pd.DataFrame:
    """Run selected scenario presets for a given token and return terminal metrics."""
    names = scenario_names or list(SCENARIO_PRESETS.keys())
    records: list[dict] = []
    for name in names:
        cfg = get_scenario_config(name, token_symbol=token_symbol)
        summary, paths = run_monte_carlo(cfg, n_paths=n_paths)
        terminal_prices = paths[:, -1]
        max_overhang = float(summary["unlock_overhang_pct"].max())
        cliff_row = summary.loc[summary["month_idx"] == 12].iloc[0]

        records.append(
            {
                "token": token_symbol.upper(),
                "scenario": name,
                "terminal_circulating_b": round(float(summary["circulating_supply"].iloc[-1]) / 1e9, 2),
                "cliff_m12_overhang_pct": round(float(cliff_row["unlock_overhang_pct"]), 2),
                "peak_overhang_pct": round(max_overhang, 2),
                "terminal_p10_usd": round(float(np.percentile(terminal_prices, 10)), 3),
                "terminal_median_usd": round(float(np.percentile(terminal_prices, 50)), 3),
                "terminal_p90_usd": round(float(np.percentile(terminal_prices, 90)), 3),
                "prob_below_tge_price_pct": round(float(np.mean(terminal_prices < cfg.initial_price_usd) * 100.0), 1),
            }
        )
    return pd.DataFrame(records)


def compare_arb_vs_ondo(n_paths: int = 400) -> pd.DataFrame:
    """Compare ARB (monthly linear post-cliff) vs. ONDO (annual step cliff) in Base Case."""
    rows: list[dict] = []
    for sym in ("ARB", "ONDO"):
        cfg = get_scenario_config("Base Case (Balanced Adoption)", token_symbol=sym)
        summary, paths = run_monte_carlo(cfg, n_paths=n_paths)
        m12 = summary.loc[summary["month_idx"] == 12].iloc[0]
        m24 = summary.loc[summary["month_idx"] == 24].iloc[0]
        rows.append(
            {
                "token": sym,
                "tge_date": summary["date"].iloc[0].strftime("%Y-%m-%d"),
                "tge_circulating_pct": round(float(summary["circulating_pct"].iloc[0]), 2),
                "m12_overhang_pct": round(float(m12["unlock_overhang_pct"]), 2),
                "m24_overhang_pct": round(float(m24["unlock_overhang_pct"]), 2),
                "peak_weighted_overhang_pct": round(float(summary["weighted_sell_overhang_pct"].max()), 2),
                "m48_circulating_pct": round(float(summary["circulating_pct"].iloc[-1]), 2),
                "terminal_median_return_vs_tge_pct": round(
                    ((float(np.percentile(paths[:, -1], 50)) / cfg.initial_price_usd) - 1.0) * 100.0,
                    1,
                ),
            }
        )
    return pd.DataFrame(rows)
