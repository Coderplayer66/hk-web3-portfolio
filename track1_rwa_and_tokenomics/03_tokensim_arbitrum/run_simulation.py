"""CLI runner for TokenSim: multi-token simulation, ARB vs. ONDO comparison & ETH-beta event study."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from tokensim.analytics import (
    compute_unlock_event_study,
    fetch_market_history,
    generate_daily_series_from_mc_path,
)
from tokensim.model import TOKEN_SPECS
from tokensim.scenarios import compare_arb_vs_ondo, compare_scenarios, get_scenario_config, run_monte_carlo

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CHART_DIR = BASE_DIR / "charts"


def render_vesting_chart(schedule_df: pd.DataFrame, out_path: Path) -> None:
    """Stacked area chart of cumulative ARB circulating supply by cohort."""
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=150)
    cohorts = [
        ("cum_airdrop", "User & DAO Airdrops (12.75%)", "#3182ce"),
        ("cum_team", "Team & Advisors (26.94%)", "#e53e3e"),
        ("cum_investors", "Investors (17.53%)", "#dd6b20"),
        ("cum_foundation", "Arbitrum Foundation (7.50%)", "#805ad5"),
        ("cum_dao_spent", "DAO Treasury Disbursements", "#38a169"),
    ]
    ax.stackplot(
        schedule_df["date"],
        [schedule_df[col].values / 1e9 for col, _, _ in cohorts],
        labels=[label for _, label, _ in cohorts],
        colors=[color for _, _, color in cohorts],
        alpha=0.86,
    )
    cliff_date = schedule_df.loc[schedule_df["month_idx"] == 12, "date"].iloc[0]
    ax.axvline(cliff_date, color="#1a202c", linestyle="--", linewidth=1.3)
    ax.text(cliff_date, 8.6, "  1-Year Cliff\n  (Mar 2024)", fontsize=8.5, fontweight="bold", color="#1a202c")

    ax.set_title("Arbitrum (ARB) Cumulative Unlocked Supply Schedule (48 Months)", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Circulating Supply (Billions ARB)", fontsize=10)
    ax.set_xlabel("Date", fontsize=10)
    ax.set_ylim(0, 10.2)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def render_overhang_chart(enriched_df: pd.DataFrame, out_path: Path) -> None:
    """Bar + line chart showing monthly token unlocks and weighted float overhang."""
    df = enriched_df[enriched_df["month_idx"] >= 1].copy()
    fig, ax1 = plt.subplots(figsize=(10.5, 5.0), dpi=150)

    ax1.bar(df["date"], df["monthly_unlock_total"] / 1e6, width=20, color="#4299e1", alpha=0.75, label="Monthly Unlock (M ARB)")
    ax1.set_ylabel("Monthly Unlock Volume (Millions ARB)", color="#2b6cb0", fontsize=10)
    ax1.set_xlabel("Date", fontsize=10)

    ax2 = ax1.twinx()
    ax2.plot(df["date"], df["unlock_overhang_pct"], color="#c53030", linewidth=2.0, marker="o", markersize=3, label="Raw Unlock Overhang (%)")
    ax2.plot(df["date"], df["weighted_sell_overhang_pct"], color="#dd6b20", linewidth=1.8, linestyle="--", label="Weighted Sell Overhang (Insider 70% / DAO 30%)")
    ax2.set_ylabel("Overhang (% of Liquid Float)", color="#c53030", fontsize=10)

    ax1.set_title("ARB Monthly Unlock Volume vs. Raw & Weighted Float Overhang", fontsize=13, fontweight="bold", pad=12)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def render_monte_carlo_chart(summary_df: pd.DataFrame, scenario_name: str, out_path: Path) -> None:
    """Fan chart of simulated ARB price percentiles (P10-P90) across 48 months."""
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=150)
    dates = summary_df["date"]

    ax.fill_between(dates, summary_df["mc_p10"], summary_df["mc_p90"], color="#bee3f8", alpha=0.55, label="P10 - P90 Band")
    ax.fill_between(dates, summary_df["mc_p25"], summary_df["mc_p75"], color="#63b3ed", alpha=0.55, label="P25 - P75 Band")
    ax.plot(dates, summary_df["mc_p50"], color="#1a365d", linewidth=2.2, label="Median Simulated Path (P50)")
    ax.plot(dates, summary_df["baseline_price_usd"], color="#dd6b20", linestyle="--", linewidth=1.6, label="Deterministic Drift Baseline")

    ax.set_title(f"TokenSim Monte Carlo Price Absorption Fan Chart — {scenario_name}", fontsize=12.5, fontweight="bold", pad=12)
    ax.set_ylabel("Simulated ARB Price (USD)", fontsize=10)
    ax.set_xlabel("Date", fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=8.5)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def render_arb_vs_ondo_chart(arb_df: pd.DataFrame, ondo_df: pd.DataFrame, out_path: Path) -> None:
    """Compare monthly unlock overhang profiles: ARB (monthly linear) vs ONDO (annual steps)."""
    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=150)
    a = arb_df[arb_df["month_idx"] >= 1]
    o = ondo_df[ondo_df["month_idx"] >= 1]

    ax.plot(a["month_idx"], a["weighted_sell_overhang_pct"], color="#2b6cb0", linewidth=2.2, marker="o", markersize=3, label="ARB (L2): 1-Yr Cliff + 36m Linear Vesting")
    ax.plot(o["month_idx"], o["weighted_sell_overhang_pct"], color="#2f855a", linewidth=2.2, marker="s", markersize=4, label="ONDO (RWA): Annual Step Tranches (M12, M24, M36, M48)")

    ax.set_title("Unlock Architecture Comparison: ARB (Linear) vs. ONDO (Annual Step Cliffs)", fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("Months Post-TGE", fontsize=10)
    ax.set_ylabel("Weighted Sell Overhang (% of Liquid Float)", fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TokenSim simulation & optional live CoinGecko backtest.")
    parser.add_argument("--live-calibration", action="store_true", help="Fetch live CoinGecko ARB & ETH history for empirical backtest.")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    arb_cfg = get_scenario_config("Base Case (Balanced Adoption)", token_symbol="ARB")
    arb_summary, _ = run_monte_carlo(arb_cfg, n_paths=500)

    ondo_cfg = get_scenario_config("Base Case (Balanced Adoption)", token_symbol="ONDO")
    ondo_summary, _ = run_monte_carlo(ondo_cfg, n_paths=500)

    comparison_df = compare_scenarios(n_paths=500, token_symbol="ARB")
    cross_token_df = compare_arb_vs_ondo(n_paths=500)

    event_mode = "SIMULATED_SYNTHETIC"
    if args.live_calibration:
        try:
            arb_hist = fetch_market_history("arbitrum", start_date="2023-03-23")
            eth_hist = fetch_market_history("ethereum", start_date="2023-03-23")
            event_study, events_df = compute_unlock_event_study(
                arb_hist, arb_summary, forward_days=14, benchmark_df=eth_hist
            )
            events_df.to_csv(DATA_DIR / "arb_historical_event_study.csv", index=False)
            event_mode = "LIVE_MARKET_ETH_ADJUSTED"
        except Exception as exc:
            print(f"[WARN] Live market fetch failed ({exc}); falling back to synthetic event study.")
            sim_daily = generate_daily_series_from_mc_path(arb_summary["date"], arb_summary["mc_p50"].values, seed=101)
            eth_daily = generate_daily_series_from_mc_path(arb_summary["date"], arb_summary["baseline_price_usd"].values, seed=202)
            event_study, events_df = compute_unlock_event_study(sim_daily, arb_summary, forward_days=14, benchmark_df=eth_daily)
            events_df.to_csv(DATA_DIR / "arb_simulated_event_study.csv", index=False)
    else:
        sim_daily = generate_daily_series_from_mc_path(arb_summary["date"], arb_summary["mc_p50"].values, seed=101)
        eth_daily = generate_daily_series_from_mc_path(arb_summary["date"], arb_summary["baseline_price_usd"].values, seed=202)
        event_study, events_df = compute_unlock_event_study(sim_daily, arb_summary, forward_days=14, benchmark_df=eth_daily)
        events_df.to_csv(DATA_DIR / "arb_simulated_event_study.csv", index=False)

    arb_summary.to_csv(DATA_DIR / "arb_vesting_and_mc_base.csv", index=False)
    ondo_summary.to_csv(DATA_DIR / "ondo_vesting_and_mc_base.csv", index=False)
    comparison_df.to_csv(DATA_DIR / "arb_scenario_comparison.csv", index=False)
    cross_token_df.to_csv(DATA_DIR / "arb_vs_ondo_comparison.csv", index=False)

    summary_payload = {
        "event_study_mode": event_mode,
        "base_case_terminal_circulating_arb": round(float(arb_summary["circulating_supply"].iloc[-1]), 2),
        "base_case_terminal_circulating_pct": round(float(arb_summary["circulating_pct"].iloc[-1]), 2),
        "cliff_month12_unlock_arb": round(float(arb_summary.loc[arb_summary["month_idx"] == 12, "monthly_unlock_total"].iloc[0]), 2),
        "cliff_month12_raw_overhang_pct": round(float(arb_summary.loc[arb_summary["month_idx"] == 12, "unlock_overhang_pct"].iloc[0]), 2),
        "cliff_month12_weighted_overhang_pct": round(float(arb_summary.loc[arb_summary["month_idx"] == 12, "weighted_sell_overhang_pct"].iloc[0]), 2),
        "steady_monthly_team_inv_unlock_arb": round(float(arb_summary.loc[arb_summary["month_idx"] == 13, "insider_unlock"].iloc[0]), 2),
        "event_study_summary": event_study,
    }
    with open(DATA_DIR / "simulation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    render_vesting_chart(arb_summary, CHART_DIR / "arb_vesting_schedule.png")
    render_overhang_chart(arb_summary, CHART_DIR / "arb_unlock_overhang.png")
    render_monte_carlo_chart(arb_summary, "Base Case (Balanced Adoption)", CHART_DIR / "arb_monte_carlo_fan.png")
    render_arb_vs_ondo_chart(arb_summary, ondo_summary, CHART_DIR / "arb_vs_ondo_overhang.png")

    print("=== Simulation Summary ===")
    print(json.dumps(summary_payload, indent=2))
    print("\n=== ARB vs. ONDO Base Case Comparison ===")
    print(cross_token_df.to_string(index=False))
    print("\n=== ARB Scenario Comparison (500 Monte Carlo Paths each) ===")
    print(comparison_df.to_string(index=False))


if __name__ == "__main__":
    main()
