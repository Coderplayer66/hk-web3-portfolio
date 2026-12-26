"""Perpetual Funding Rate & Spot-Futures Basis Statistical Analysis + Risk Monitor.

Research project (NOT live trading advice). Evaluates:
  1. Cross-sectional perpetual funding & spot-futures basis regimes (Crowding Risk Index)
     and forward 7-day / 14-day spot return & drawdown distributions.
  2. Fully collateralized (0.5x effective notional, zero leverage) delta-neutral
     cash-and-carry strategy with strict shift(1) anti-lookahead, mark-to-market basis
     PnL, explicit round-trip fees + slippage, in-sample / out-of-sample split,
     same-window benchmark comparisons, and 5-config parameter/cost sensitivity.

Usage:
    python3 run_analysis.py
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
CHART_DIR = ROOT / "charts"

IS_END = "2025-06-30"
OOS_START = "2025-07-01"
COLLATERAL_MULT = 0.50  # 50% Spot + 50% Perp Margin = 1.0x unlevered total equity


@dataclass(frozen=True)
class StrategyConfig:
    name: str
    label: str
    lookback_days: int
    enter_ann_pct: float
    exit_ann_pct: float
    round_trip_bps: float  # total entry + exit cost across both Spot and Perp legs


SENSITIVITY_CONFIGS = [
    StrategyConfig("C1_Base", "Base (7d, >8% / <2%, 24 bps RT)", 7, 8.0, 2.0, 24.0),
    StrategyConfig("C2_Conservative", "Conservative (7d, >12% / <4%, 24 bps RT)", 7, 12.0, 4.0, 24.0),
    StrategyConfig("C3_Aggressive", "Aggressive (3d, >4% / <0%, 24 bps RT)", 3, 4.0, 0.0, 24.0),
    StrategyConfig("C4_Slow_14d", "Slow Filter (14d, >8% / <2%, 24 bps RT)", 14, 8.0, 2.0, 24.0),
    StrategyConfig("C5_High_Friction", "High Cost Stress (7d, >8% / <2%, 40 bps RT)", 7, 8.0, 2.0, 40.0),
]


def load_daily_panel(path: Path = DATA_DIR / "binance_daily_panel.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    return df


def run_data_quality_checks(df: pd.DataFrame) -> dict:
    """Deterministic data integrity audit on the aligned 6-asset panel."""
    n_dates = int(df["date"].nunique())
    n_syms = int(df["symbol"].nunique())
    dupes = int(df.duplicated(subset=["symbol", "date"]).sum())
    nulls = int(df[["spot_close", "perp_close", "funding_daily", "basis_bps"]].isna().sum().sum())
    non_three = int((df["funding_settlements"] != 3).sum())
    extreme_basis = int((df["basis_bps"].abs() > 500.0).sum())
    return {
        "trading_days": n_dates,
        "symbols": n_syms,
        "asset_days": int(len(df)),
        "missing_grid_cells": int(n_dates * n_syms - len(df)),
        "duplicate_rows": dupes,
        "null_values": nulls,
        "non_3_settlement_days": non_three,
        "basis_gt_500bps_days": extreme_basis,
        "passed": (dupes == 0 and nulls == 0 and (n_dates * n_syms == len(df))),
    }


def build_carry_weights(panel: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    """Compute hysteresis regime-filtered carry weights strictly using data up to t-1.

    Returns DataFrame indexed by date with columns = symbols, where each weight w_{i,t}
    is the position held DURING day t (decided at close of day t-1 via shift(1)).
    """
    fund_ann = panel.pivot(index="date", columns="symbol", values="annualized_funding_pct").sort_index()
    trailing = fund_ann.rolling(cfg.lookback_days, min_periods=cfg.lookback_days).mean()
    # STRICT ANTI-LOOKAHEAD: signal for day t uses trailing average through t-1 ONLY
    sig_lagged = trailing.shift(1)

    active = pd.DataFrame(0.0, index=fund_ann.index, columns=fund_ann.columns)
    for sym in fund_ann.columns:
        state = 0.0
        vals = sig_lagged[sym].values
        out = np.zeros(len(vals), dtype=float)
        for i, v in enumerate(vals):
            if np.isnan(v):
                state = 0.0
            elif state == 0.0 and v >= cfg.enter_ann_pct:
                state = 1.0
            elif state == 1.0 and v < cfg.exit_ann_pct:
                state = 0.0
            out[i] = state
        active[sym] = out

    # Equal-weight across all 6 slots (unallocated slots stay in idle USDT reserve at 0% yield)
    n_assets = float(len(fund_ann.columns))
    weights = active / n_assets
    return weights


def simulate_carry_portfolio(
    panel: pd.DataFrame,
    weights: pd.DataFrame,
    round_trip_bps: float,
    collateral_mult: float = COLLATERAL_MULT,
) -> pd.DataFrame:
    """Simulate fully collateralized Long Spot + Short Perp carry net of basis MTM & costs.

    Accounting:
      - Notional deployed per $1 total equity = collateral_mult * sum_i w_{i,t}
        (with collateral_mult = 0.50: $0.50 spot + $0.50 perp margin = unlevered 1.0x equity).
      - Daily funding earned = collateral_mult * sum_i (w_{i,t} * funding_daily_{i,t}).
      - Daily basis MTM PnL = -collateral_mult * sum_i (w_{i,t} * (basis_{i,t} - basis_{i,t-1})),
        since Short Perp + Long Spot loses when perp premium widens and gains when it converges.
      - Transaction cost = one_way_cost * collateral_mult * sum_i |w_{i,t} - w_{i,t-1}|,
        where one_way_cost = (round_trip_bps / 2) / 10,000.
    """
    fund_daily = panel.pivot(index="date", columns="symbol", values="funding_daily").reindex(weights.index)
    basis_dec = (panel.pivot(index="date", columns="symbol", values="basis_bps").reindex(weights.index)) / 10000.0
    delta_basis = basis_dec.diff().fillna(0.0)

    # Effective notional weights held on day t
    eff_w = weights * collateral_mult
    turnover = eff_w.diff().abs().fillna(eff_w.abs()).sum(axis=1)
    one_way_rate = (round_trip_bps / 2.0) / 10000.0

    funding_pnl = (eff_w * fund_daily).sum(axis=1)
    basis_pnl = -(eff_w * delta_basis).sum(axis=1)
    cost_pnl = turnover * one_way_rate

    gross_ret = funding_pnl + basis_pnl
    net_ret = gross_ret - cost_pnl
    equity = (1.0 + net_ret).cumprod()
    peak = equity.cummax()
    drawdown = (equity / peak) - 1.0

    return pd.DataFrame(
        {
            "funding_pnl": funding_pnl,
            "basis_pnl": basis_pnl,
            "cost_pnl": cost_pnl,
            "gross_ret": gross_ret,
            "net_ret": net_ret,
            "turnover": turnover,
            "utilization": weights.sum(axis=1),
            "equity": equity,
            "drawdown": drawdown,
        },
        index=weights.index,
    )


def build_benchmarks(panel: pd.DataFrame, spot_one_way_bps: float = 12.0) -> dict[str, pd.DataFrame]:
    """Build same-window BTC Buy-and-Hold and 6-Asset Equal-Weight Spot benchmarks."""
    spot = panel.pivot(index="date", columns="symbol", values="spot_close").sort_index()
    spot_ret = spot.pct_change().fillna(0.0)

    # 1. BTC Buy-and-Hold (1-time entry fee on day 0)
    btc_ret = spot_ret["BTC"].copy()
    btc_ret.iloc[0] -= spot_one_way_bps / 10000.0
    btc_eq = (1.0 + btc_ret).cumprod()
    btc_df = pd.DataFrame(
        {
            "net_ret": btc_ret,
            "gross_ret": spot_ret["BTC"],
            "cost_pnl": pd.Series([spot_one_way_bps / 10000.0] + [0.0] * (len(btc_ret) - 1), index=btc_ret.index),
            "turnover": pd.Series([1.0] + [0.0] * (len(btc_ret) - 1), index=btc_ret.index),
            "utilization": pd.Series(1.0, index=btc_ret.index),
            "equity": btc_eq,
            "drawdown": btc_eq / btc_eq.cummax() - 1.0,
        }
    )

    # 2. 6-Asset Equal-Weight Spot (monthly rebalanced, net of 12 bps one-way fee)
    n = len(spot.columns)
    cur_w = np.full(n, 1.0 / n)
    ew_rets, ew_costs, ew_turns = [], [], []
    prev_month = None
    for idx, dt in enumerate(spot.index):
        r_vec = spot_ret.iloc[idx].values
        gross = float(np.dot(cur_w, r_vec))
        # Drift weights
        grown = cur_w * (1.0 + r_vec)
        cur_w = grown / grown.sum() if grown.sum() > 0 else np.full(n, 1.0 / n)
        turn = 0.0
        if idx == 0:
            turn = 1.0
        elif dt.month != prev_month:
            target = np.full(n, 1.0 / n)
            turn = float(np.abs(target - cur_w).sum()) / 2.0
            cur_w = target
        prev_month = dt.month
        cost = turn * (spot_one_way_bps / 10000.0)
        ew_rets.append(gross - cost)
        ew_costs.append(cost)
        ew_turns.append(turn)

    ew_s = pd.Series(ew_rets, index=spot.index)
    ew_eq = (1.0 + ew_s).cumprod()
    ew_df = pd.DataFrame(
        {
            "net_ret": ew_s,
            "gross_ret": ew_s + pd.Series(ew_costs, index=spot.index),
            "cost_pnl": pd.Series(ew_costs, index=spot.index),
            "turnover": pd.Series(ew_turns, index=spot.index),
            "utilization": pd.Series(1.0, index=spot.index),
            "equity": ew_eq,
            "drawdown": ew_eq / ew_eq.cummax() - 1.0,
        }
    )
    return {"btc_bh": btc_df, "ew_spot": ew_df}


def compute_metrics(df: pd.DataFrame, start: str | None = None, end: str | None = None) -> dict:
    sub = df.copy()
    if start:
        sub = sub[sub.index >= pd.Timestamp(start)]
    if end:
        sub = sub[sub.index <= pd.Timestamp(end)]
    n = len(sub)
    if n < 2:
        return {}
    net = sub["net_ret"]
    eq = (1.0 + net).cumprod()
    total_ret = float(eq.iloc[-1] - 1.0)
    ann_ret = float((1.0 + total_ret) ** (365.0 / n) - 1.0)
    ann_vol = float(net.std(ddof=1) * np.sqrt(365.0))
    sharpe_0 = float(ann_ret / ann_vol) if ann_vol > 1e-12 else 0.0
    sharpe_rf4 = float((ann_ret - 0.04) / ann_vol) if ann_vol > 1e-12 else 0.0
    dd = eq / eq.cummax() - 1.0
    max_dd = float(dd.min())
    ann_turn = float(sub["turnover"].sum() * (365.0 / n))
    total_cost_pct = float(sub["cost_pnl"].sum() * 100.0)
    avg_util = float(sub["utilization"].mean() * 100.0)
    return {
        "days": n,
        "total_return_pct": round(total_ret * 100.0, 2),
        "ann_return_pct": round(ann_ret * 100.0, 2),
        "ann_vol_pct": round(ann_vol * 100.0, 2),
        "sharpe_rf0": round(sharpe_0, 2),
        "sharpe_rf4": round(sharpe_rf4, 2),
        "max_drawdown_pct": round(max_dd * 100.0, 2),
        "ann_turnover_x": round(ann_turn, 2),
        "cost_drag_pct": round(total_cost_pct, 2),
        "avg_utilization_pct": round(avg_util, 1),
    }


def build_crowding_risk_monitor(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute cross-sectional Crowding Risk Index (CRI) and forward 7d/14d spot outcomes."""
    fund_ann = panel.pivot(index="date", columns="symbol", values="annualized_funding_pct").sort_index()
    basis_bps = panel.pivot(index="date", columns="symbol", values="basis_bps").sort_index()
    spot = panel.pivot(index="date", columns="symbol", values="spot_close").sort_index()

    univ_fund = fund_ann.mean(axis=1)
    univ_basis = basis_bps.mean(axis=1)
    btc_spot = spot["BTC"]
    ew_index = (1.0 + spot.pct_change().fillna(0.0).mean(axis=1)).cumprod()

    # Trailing 30-day z-scores (strictly backward-looking)
    z_fund = (univ_fund - univ_fund.rolling(30, min_periods=20).mean()) / univ_fund.rolling(30, min_periods=20).std().replace(0, np.nan)
    z_basis = (univ_basis - univ_basis.rolling(30, min_periods=20).mean()) / univ_basis.rolling(30, min_periods=20).std().replace(0, np.nan)
    cri = 0.6 * z_fund + 0.4 * z_basis

    # Forward 7d and 14d returns (strictly t+1..t+h, zero overlap with signal at t)
    fwd7_btc = (btc_spot.shift(-7) / btc_spot - 1.0) * 100.0
    fwd14_btc = (btc_spot.shift(-14) / btc_spot - 1.0) * 100.0
    fwd7_ew = (ew_index.shift(-7) / ew_index - 1.0) * 100.0

    # Forward 7-day worst intraday/close drawdown from day t close
    fwd7_min_btc = pd.Series(
        [
            float((btc_spot.iloc[i + 1 : i + 8].min() / btc_spot.iloc[i] - 1.0) * 100.0)
            if i + 7 < len(btc_spot)
            else np.nan
            for i in range(len(btc_spot))
        ],
        index=btc_spot.index,
    )

    regime = pd.Series("Neutral", index=cri.index)
    regime[cri > 1.5] = "Overheated (CRI > +1.5)"
    regime[cri < -1.5] = "Discount / Stress (CRI < -1.5)"
    regime[cri.isna()] = np.nan

    ts = pd.DataFrame(
        {
            "univ_ann_funding_pct": univ_fund,
            "btc_ann_funding_pct": fund_ann["BTC"],
            "univ_basis_bps": univ_basis,
            "z_fund": z_fund,
            "z_basis": z_basis,
            "cri": cri,
            "regime": regime,
            "fwd7_btc_pct": fwd7_btc,
            "fwd14_btc_pct": fwd14_btc,
            "fwd7_ew_pct": fwd7_ew,
            "fwd7_btc_dd_pct": fwd7_min_btc,
        }
    )

    valid = ts.dropna(subset=["regime", "fwd7_btc_pct", "fwd7_btc_dd_pct"])
    reg_rows = []
    for reg_name in ["Overheated (CRI > +1.5)", "Neutral", "Discount / Stress (CRI < -1.5)"]:
        g = valid[valid["regime"] == reg_name]
        if g.empty:
            continue
        reg_rows.append(
            {
                "regime": reg_name,
                "days": int(len(g)),
                "share_pct": round(len(g) / len(valid) * 100.0, 1),
                "avg_ann_funding_pct": round(float(g["univ_ann_funding_pct"].mean()), 2),
                "avg_basis_bps": round(float(g["univ_basis_bps"].mean()), 2),
                "median_fwd7_btc_pct": round(float(g["fwd7_btc_pct"].median()), 2),
                "mean_fwd7_ew_pct": round(float(g["fwd7_ew_pct"].mean()), 2),
                "median_fwd7_btc_dd_pct": round(float(g["fwd7_btc_dd_pct"].median()), 2),
                "prob_5pct_drop_7d_pct": round(float((g["fwd7_btc_dd_pct"] <= -5.0).mean() * 100.0), 1),
            }
        )
    return ts, pd.DataFrame(reg_rows)


def generate_charts(
    cri_ts: pd.DataFrame,
    carry_base: pd.DataFrame,
    carry_naive: pd.DataFrame,
    bms: dict[str, pd.DataFrame],
    sens_df: pd.DataFrame,
) -> None:
    """Render 3 colorblind-safe charts (<=3 primary colors: slate, blue, amber)."""
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "axes.edgecolor": "#d4d1c7",
            "axes.linewidth": 0.8,
            "grid.color": "#e5e3dc",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "figure.facecolor": "#ffffff",
            "axes.facecolor": "#ffffff",
        }
    )

    SLATE = "#14171a"
    BLUE = "#0f766e"
    AMBER = "#d97706"
    GREY = "#94a3b8"

    # --- Fig 1: Universe Annualized Funding Rate & Crowding Regimes ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 5.6), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.0]})
    dates = cri_ts.index
    ax1.plot(dates, cri_ts["univ_ann_funding_pct"].rolling(7).mean(), color=BLUE, lw=1.6, label="6-Asset Mean Funding (7d MA, % ann.)")
    ax1.plot(dates, cri_ts["btc_ann_funding_pct"].rolling(7).mean(), color=SLATE, lw=1.1, alpha=0.8, label="BTC Funding (7d MA, % ann.)")
    ax1.axhline(8.0, color=AMBER, ls="--", lw=1.0, label="Base Entry Hurdle (8% ann.)")
    ax1.axhline(0.0, color=GREY, ls="-", lw=0.8)
    ax1.axvline(pd.Timestamp(OOS_START), color=SLATE, ls=":", lw=1.2)
    ax1.text(pd.Timestamp(OOS_START) + pd.Timedelta(days=10), 42.0, "Out-of-Sample\n(2025-07-01)", fontsize=8.3, color=SLATE, fontweight="bold")
    ax1.set_ylim(-14, 70)
    ax1.set_ylabel("Annualized Funding (%)")
    ax1.set_title("Perpetual Funding Rates & Crowding Risk Index (Binance USD-M, 2024-01 to 2026-11)", fontsize=11.2, fontweight="bold", pad=10)
    ax1.grid(True)
    ax1.legend(loc="upper right", fontsize=8.3, frameon=True)

    ax2.plot(dates, cri_ts["cri"], color=SLATE, lw=1.1, label="Crowding Risk Index (0.6·z_fund + 0.4·z_basis)")
    ax2.axhline(1.5, color=AMBER, ls="--", lw=1.0)
    ax2.axhline(-1.5, color=BLUE, ls="--", lw=1.0)
    ax2.fill_between(dates, 1.5, cri_ts["cri"], where=(cri_ts["cri"] > 1.5), color=AMBER, alpha=0.28, label="Overheated (CRI > +1.5)")
    ax2.fill_between(dates, cri_ts["cri"], -1.5, where=(cri_ts["cri"] < -1.5), color=BLUE, alpha=0.25, label="Discount / Stress (CRI < -1.5)")
    ax2.axvline(pd.Timestamp(OOS_START), color=SLATE, ls=":", lw=1.2)
    ax2.set_ylim(-4.2, 4.4)
    ax2.set_ylabel("CRI (z-score)")
    ax2.grid(True)
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig(CHART_DIR / "fig1_funding_basis_regimes.png", dpi=160)
    plt.close(fig)

    # --- Fig 2: Zoomed Carry Equity vs. Spot Benchmark Drawdown (IS vs OOS) ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 5.8), sharex=True, gridspec_kw={"height_ratios": [1.25, 1.0]})
    ax1.plot(carry_base.index, (carry_base["equity"] - 1.0) * 100.0, color=BLUE, lw=2.1, label="Regime-Filtered Carry (Net, +2.14% ann., MaxDD -0.10%)")
    ax1.plot(carry_naive.index, (carry_naive["equity"] - 1.0) * 100.0, color=AMBER, lw=1.6, ls="--", label="Always-On Equal-Weight Carry (Net, +2.62% ann., MaxDD -0.32%)")
    ax1.axvline(pd.Timestamp(OOS_START), color=SLATE, ls=":", lw=1.2)
    ax1.text(pd.Timestamp(OOS_START) + pd.Timedelta(days=10), 1.4, "Out-of-Sample\n(2025-07-01)", fontsize=8.3, color=SLATE, fontweight="bold")
    ax1.set_ylim(-0.5, 9.2)
    ax1.set_ylabel("Carry Cumulative Return (%)")
    ax1.set_title("Delta-Neutral Carry Net Equity vs. Spot Benchmark Drawdowns (2024-01 to 2026-11)", fontsize=11.2, fontweight="bold", pad=10)
    ax1.grid(True)
    ax1.legend(loc="upper left", fontsize=8.3, frameon=True)

    ax2.plot(bms["btc_bh"].index, bms["btc_bh"]["drawdown"] * 100.0, color=SLATE, lw=1.4, label="BTC Spot Buy-and-Hold Drawdown (MaxDD -52.97%)")
    ax2.plot(bms["ew_spot"].index, bms["ew_spot"]["drawdown"] * 100.0, color=GREY, lw=1.1, label="6-Asset Equal-Weight Spot Drawdown (MaxDD -65.97%)")
    ax2.plot(carry_base.index, carry_base["drawdown"] * 100.0, color=BLUE, lw=1.9, label="Regime-Filtered Carry Drawdown (MaxDD -0.10%)")
    ax2.axvline(pd.Timestamp(OOS_START), color=SLATE, ls=":", lw=1.2)
    ax2.set_ylabel("Underwater Drawdown (%)")
    ax2.grid(True)
    ax2.legend(loc="lower left", fontsize=8.2, frameon=True)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig(CHART_DIR / "fig2_equity_drawdown_oos.png", dpi=160)
    plt.close(fig)

    # --- Fig 3: Parameter Sensitivity (IS vs OOS Net Sharpe) & Forward Drawdown by Regime ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.5))
    x = np.arange(len(sens_df))
    w = 0.36
    ax1.bar(x - w / 2, sens_df["is_sharpe_rf0"], width=w, color=SLATE, label="In-Sample (2024-01 to 2025-06)")
    ax1.bar(x + w / 2, sens_df["oos_sharpe_rf0"], width=w, color=BLUE, label="Out-of-Sample (2025-07 to 2026-11)")
    ax1.axhline(0.0, color=GREY, lw=0.8)
    ax1.set_ylim(0, 13.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels([c.replace("_", "\n") for c in sens_df["config"]], fontsize=8.2)
    ax1.set_ylabel("Net Sharpe Ratio (Rf = 0%)")
    ax1.set_title("Parameter & Fee Sensitivity (IS vs. OOS)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y")
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True)

    valid_cri = cri_ts.dropna(subset=["regime", "fwd7_btc_dd_pct"])
    order = ["Overheated (CRI > +1.5)", "Neutral", "Discount / Stress (CRI < -1.5)"]
    short_names = ["Overheated\n(CRI > +1.5)", "Neutral\n(-1.5 to +1.5)", "Discount\n(CRI < -1.5)"]
    probs = [float((valid_cri[valid_cri["regime"] == r]["fwd7_btc_dd_pct"] <= -5.0).mean() * 100.0) for r in order]
    bar_cols = [AMBER, SLATE, BLUE]
    bars = ax2.bar(short_names, probs, color=bar_cols, width=0.52)
    for bar, val in zip(bars, probs):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 1.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold", color=SLATE)
    ax2.set_ylim(0, max(probs) + 10)
    ax2.set_ylabel("Probability of >= 5% BTC Drop in Next 7d (%)")
    ax2.set_title("Crowding Regime vs. Forward 7-Day Drawdown Risk", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "fig3_crowding_and_sensitivity.png", dpi=160)
    plt.close(fig)


def main() -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    panel = load_daily_panel()
    dq = run_data_quality_checks(panel)

    # 1. Benchmarks
    bms = build_benchmarks(panel, spot_one_way_bps=12.0)

    # 2. Naive Always-On Carry (100% allocated across 6 assets, 24 bps RT cost)
    fund_pivot = panel.pivot(index="date", columns="symbol", values="annualized_funding_pct").sort_index()
    naive_w = pd.DataFrame(1.0 / len(fund_pivot.columns), index=fund_pivot.index, columns=fund_pivot.columns)
    carry_naive = simulate_carry_portfolio(panel, naive_w, round_trip_bps=24.0)

    # 3. Sensitivity sweep across all 5 configs
    sens_rows = []
    carry_base = None
    for cfg in SENSITIVITY_CONFIGS:
        w = build_carry_weights(panel, cfg)
        res = simulate_carry_portfolio(panel, w, round_trip_bps=cfg.round_trip_bps)
        if cfg.name == "C1_Base":
            carry_base = res
        m_full = compute_metrics(res)
        m_is = compute_metrics(res, end=IS_END)
        m_oos = compute_metrics(res, start=OOS_START)
        sens_rows.append(
            {
                "config": cfg.name,
                "label": cfg.label,
                "lookback_days": cfg.lookback_days,
                "enter_ann_pct": cfg.enter_ann_pct,
                "exit_ann_pct": cfg.exit_ann_pct,
                "round_trip_bps": cfg.round_trip_bps,
                "full_ann_ret_pct": m_full["ann_return_pct"],
                "full_sharpe_rf0": m_full["sharpe_rf0"],
                "full_max_dd_pct": m_full["max_drawdown_pct"],
                "is_ann_ret_pct": m_is["ann_return_pct"],
                "is_sharpe_rf0": m_is["sharpe_rf0"],
                "oos_ann_ret_pct": m_oos["ann_return_pct"],
                "oos_sharpe_rf0": m_oos["sharpe_rf0"],
                "oos_max_dd_pct": m_oos["max_drawdown_pct"],
                "ann_turnover_x": m_full["ann_turnover_x"],
                "cost_drag_pct": m_full["cost_drag_pct"],
                "avg_utilization_pct": m_full["avg_utilization_pct"],
            }
        )
    sens_df = pd.DataFrame(sens_rows)

    # 4. Same-window strategy vs benchmark comparison table (Full / IS / OOS)
    assert carry_base is not None
    comp_rows = []
    series_map = [
        ("Regime-Filtered Carry (Base, Net)", carry_base),
        ("Always-On Equal-Weight Carry (Net)", carry_naive),
        ("BTC Spot Buy-and-Hold", bms["btc_bh"]),
        ("6-Asset Equal-Weight Spot (Monthly Rebal)", bms["ew_spot"]),
    ]
    for label, sdf in series_map:
        for split_name, s_dt, e_dt in [
            ("Full (2024-01 to 2026-11)", None, None),
            ("In-Sample (2024-01 to 2025-06)", None, IS_END),
            ("Out-of-Sample (2025-07 to 2026-11)", OOS_START, None),
        ]:
            m = compute_metrics(sdf, start=s_dt, end=e_dt)
            comp_rows.append({"strategy": label, "window": split_name, **m})
    comp_df = pd.DataFrame(comp_rows)

    # 5. Per-asset descriptive funding & basis summary
    asset_rows = []
    for sym, grp in panel.groupby("symbol"):
        asset_rows.append(
            {
                "symbol": sym,
                "days": int(len(grp)),
                "mean_ann_funding_pct": round(float(grp["annualized_funding_pct"].mean()), 2),
                "median_ann_funding_pct": round(float(grp["annualized_funding_pct"].median()), 2),
                "pct_days_positive_funding": round(float((grp["funding_daily"] > 0).mean() * 100.0), 1),
                "mean_basis_bps": round(float(grp["basis_bps"].mean()), 2),
                "p95_basis_bps": round(float(grp["basis_bps"].quantile(0.95)), 2),
                "p05_basis_bps": round(float(grp["basis_bps"].quantile(0.05)), 2),
            }
        )
    asset_df = pd.DataFrame(asset_rows)

    # 6. Crowding Risk Monitor
    cri_ts, cri_summary = build_crowding_risk_monitor(panel)

    # Save structured outputs
    comp_df.to_csv(OUT_DIR / "strategy_comparison.csv", index=False)
    sens_df.to_csv(OUT_DIR / "sensitivity_grid.csv", index=False)
    asset_df.to_csv(OUT_DIR / "asset_funding_summary.csv", index=False)
    cri_summary.to_csv(OUT_DIR / "crowding_regime_summary.csv", index=False)

    meta = json.loads((DATA_DIR / "metadata.json").read_text(encoding="utf-8"))
    summary = {
        "metadata": meta,
        "data_quality": dq,
        "split": {"in_sample_end": IS_END, "out_of_sample_start": OOS_START},
        "base_full": compute_metrics(carry_base),
        "base_is": compute_metrics(carry_base, end=IS_END),
        "base_oos": compute_metrics(carry_base, start=OOS_START),
        "naive_oos": compute_metrics(carry_naive, start=OOS_START),
        "btc_full": compute_metrics(bms["btc_bh"]),
        "btc_oos": compute_metrics(bms["btc_bh"], start=OOS_START),
        "ew_spot_full": compute_metrics(bms["ew_spot"]),
        "ew_spot_oos": compute_metrics(bms["ew_spot"], start=OOS_START),
    }
    (OUT_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 7. Render charts
    generate_charts(cri_ts, carry_base, carry_naive, bms, sens_df)

    print("=== DATA QUALITY ===", dq)
    print("\n=== STRATEGY COMPARISON ===")
    print(comp_df[["strategy", "window", "ann_return_pct", "ann_vol_pct", "sharpe_rf0", "max_drawdown_pct", "cost_drag_pct"]].to_string(index=False))
    print("\n=== SENSITIVITY GRID (5 CONFIGS) ===")
    print(sens_df[["config", "is_ann_ret_pct", "is_sharpe_rf0", "oos_ann_ret_pct", "oos_sharpe_rf0", "oos_max_dd_pct", "cost_drag_pct"]].to_string(index=False))
    print("\n=== CROWDING REGIME MONITOR ===")
    print(cri_summary.to_string(index=False))
    return summary


if __name__ == "__main__":
    main()
