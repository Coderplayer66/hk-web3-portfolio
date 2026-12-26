"""RWA On-Chain & Protocol TVL Data Pipeline.

Fetches live TVL data for major Real-World Asset (RWA) protocols from the
DefiLlama public API (with multi-slug resolution and chainTvls fallback),
computes growth/concentration KPIs, exports cleaned CSV/JSON artifacts,
and renders summary charts.

Usage:
    # Live mode (queries DefiLlama API; requires network access):
    python3 scripts/fetch_rwa_metrics.py

    # Offline / Demo mode (uses clearly-labeled synthetic sample data):
    python3 scripts/fetch_rwa_metrics.py --demo
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CHART_DIR = BASE_DIR / "charts"

TARGET_PROTOCOLS = [
    {
        "slugs": ["maple"],
        "name": "Maple Finance",
        "vertical": "Institutional Credit",
    },
    {
        "slugs": ["huma"],
        "name": "Huma Finance",
        "vertical": "PayFi & Receivables Credit",
    },
    {
        "slugs": ["ethena-usdtb"],
        "name": "Ethena USDtb",
        "vertical": "Tokenized Treasuries",
    },
    {
        "slugs": ["realt-tokens"],
        "name": "RealT",
        "vertical": "Tokenized Real Estate",
    },
    {
        "slugs": ["frax-usd"],
        "name": "Frax USD",
        "vertical": "Tokenized Treasuries",
    },
    {
        "slugs": ["sky-rwa"],
        "name": "Sky RWA",
        "vertical": "Tokenized Treasuries",
    },
]


@dataclass
class PipelineResult:
    """Container for processed RWA metrics and metadata."""

    tvl_timeseries: pd.DataFrame
    summary_table: pd.DataFrame
    kpis: dict[str, Any]
    is_demo: bool


def bucket_ticket_size(amount_usd: float) -> str:
    """Classify a transaction or holder balance into institutional/retail tiers."""
    if amount_usd >= 1_000_000:
        return "1. Whale / Institutional (>= $1M)"
    if amount_usd >= 100_000:
        return "2. Fund / Corporate ($100k - $1M)"
    if amount_usd >= 10_000:
        return "3. HNW / Accredited ($10k - $100k)"
    return "4. Retail (< $10k)"


def compute_hhi_and_top_share(balances: list[float], top_n: int = 10) -> dict[str, float]:
    """Compute Herfindahl-Hirschman Index (0-10000) and Top-N holder share (%)."""
    positive = sorted([b for b in balances if b > 0], reverse=True)
    total = sum(positive)
    if total <= 0:
        return {"hhi": 0.0, "top_n_share_pct": 0.0, "holder_count": 0}
    shares = [b / total for b in positive]
    hhi = sum((s * 100.0) ** 2 for s in shares)
    top_share = 100.0 * sum(positive[:top_n]) / total
    return {
        "hhi": round(hhi, 2),
        "top_n_share_pct": round(top_share, 2),
        "holder_count": len(positive),
    }


def _extract_tvl_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract TVL time series from root `tvl` or aggregate across `chainTvls`."""
    tvl_rows = payload.get("tvl") or []
    if tvl_rows:
        return tvl_rows

    chain_tvls = payload.get("chainTvls") or {}
    merged: dict[int, float] = {}
    for chain_name, chain_data in chain_tvls.items():
        if "-" in chain_name or chain_name in ("borrowed", "staking", "pool2"):
            continue
        for pt in chain_data.get("tvl", []):
            ts = int(pt["date"])
            merged[ts] = merged.get(ts, 0.0) + float(pt.get("totalLiquidityUSD", 0.0))
    return [{"date": ts, "totalLiquidityUSD": val} for ts, val in sorted(merged.items())]


def fetch_defillama_protocol(slug: str, timeout: int = 45) -> pd.DataFrame:
    """Fetch daily historical TVL for a single protocol from DefiLlama."""
    url = f"https://api.llama.fi/protocol/{slug}"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    tvl_rows = _extract_tvl_rows(payload)
    if not tvl_rows:
        return pd.DataFrame(columns=["date", "tvl_usd", "slug"])

    df = pd.DataFrame(tvl_rows)
    df["date"] = pd.to_datetime(df["date"], unit="s", utc=True).dt.tz_localize(None).dt.normalize()
    df = df.rename(columns={"totalLiquidityUSD": "tvl_usd"})
    df = df[["date", "tvl_usd"]].drop_duplicates(subset=["date"]).sort_values("date")
    df["slug"] = slug
    return df


def _discover_slug_map(timeout: int = 45) -> list[dict[str, Any]]:
    """Fetch full protocol directory from DefiLlama to resolve renamed slugs."""
    try:
        resp = requests.get("https://api.llama.fi/protocols", timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        print(f"[WARN] DefiLlama /protocols lookup failed: {exc}")
        return []


def fetch_live_rwa_data(days: int = 365) -> pd.DataFrame:
    """Fetch live TVL data across configured RWA protocols using exact slug matching only."""
    frames: list[pd.DataFrame] = []
    cutoff = pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=days)

    for proto in TARGET_PROTOCOLS:
        fetched = pd.DataFrame()
        errors: list[str] = []

        for slug in proto["slugs"]:
            try:
                df = fetch_defillama_protocol(slug)
                if not df.empty:
                    fetched = df
                    break
                errors.append(f"{slug}: empty tvl")
            except Exception as exc:
                errors.append(f"{slug}: {type(exc).__name__}({exc})")
                continue

        if fetched.empty:
            print(f"[WARN] Could not fetch {proto['name']} from DefiLlama -> {'; '.join(errors[:3])}")
            continue

        fetched = fetched[fetched["date"] >= cutoff].copy()
        if fetched.empty:
            continue
        fetched["protocol"] = proto["name"]
        fetched["vertical"] = proto["vertical"]
        frames.append(fetched)

    if not frames:
        raise RuntimeError(
            "Failed to fetch any live protocol data from DefiLlama. "
            "Check network access or run with --demo for offline synthetic mode."
        )
    return pd.concat(frames, ignore_index=True)


def generate_demo_rwa_data(days: int = 365, seed: int = 42) -> pd.DataFrame:
    """Generate clearly-labeled synthetic RWA TVL data for offline demos/tests."""
    rng = np.random.default_rng(seed)
    end_date = pd.Timestamp("2026-11-30")
    dates = pd.date_range(end=end_date, periods=days, freq="D")

    base_configs = [
        ("ondo-yield-assets", "Ondo Finance", "Tokenized Treasuries", 550e6, 0.0022),
        ("centrifuge-protocol", "Centrifuge", "Private Credit / RWA Infra", 260e6, 0.0008),
        ("maple", "Maple Finance", "Institutional Credit", 190e6, 0.0018),
        ("openeden-tbill", "OpenEden", "Tokenized Treasuries", 95e6, 0.0020),
        ("backedfi", "Backed Finance", "Tokenized Equities & Bonds", 65e6, 0.0015),
    ]

    frames: list[pd.DataFrame] = []
    for slug, name, vertical, start_tvl, daily_drift in base_configs:
        shocks = rng.normal(loc=daily_drift, scale=0.011, size=days)
        growth = np.exp(np.cumsum(shocks))
        tvl_series = start_tvl * growth
        frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "tvl_usd": np.round(tvl_series, 2),
                    "slug": slug,
                    "protocol": name,
                    "vertical": vertical,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def analyze_rwa_metrics(raw_df: pd.DataFrame, is_demo: bool) -> PipelineResult:
    """Clean time series and compute protocol & sector KPIs."""
    df = raw_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["protocol", "date"]).reset_index(drop=True)

    summary_rows: list[dict[str, Any]] = []
    for protocol, grp in df.groupby("protocol"):
        grp = grp.sort_values("date")
        latest_tvl = float(grp["tvl_usd"].iloc[-1])
        first_tvl = float(grp["tvl_usd"].iloc[0])
        tvl_30d_ago = float(grp["tvl_usd"].iloc[max(0, len(grp) - 31)])
        tvl_90d_ago = float(grp["tvl_usd"].iloc[max(0, len(grp) - 91)])

        pct_30d = ((latest_tvl / tvl_30d_ago) - 1.0) * 100.0 if tvl_30d_ago > 0 else 0.0
        pct_90d = ((latest_tvl / tvl_90d_ago) - 1.0) * 100.0 if tvl_90d_ago > 0 else 0.0
        pct_total = ((latest_tvl / first_tvl) - 1.0) * 100.0 if first_tvl > 0 else 0.0

        summary_rows.append(
            {
                "protocol": protocol,
                "vertical": grp["vertical"].iloc[0],
                "latest_date": grp["date"].iloc[-1].strftime("%Y-%m-%d"),
                "latest_tvl_usd": round(latest_tvl, 2),
                "change_30d_pct": round(pct_30d, 2),
                "change_90d_pct": round(pct_90d, 2),
                "change_period_pct": round(pct_total, 2),
            }
        )

    summary_df = pd.DataFrame(summary_rows).sort_values("latest_tvl_usd", ascending=False).reset_index(drop=True)
    total_tvl = float(summary_df["latest_tvl_usd"].sum())
    summary_df["market_share_pct"] = (summary_df["latest_tvl_usd"] / total_tvl * 100.0).round(2) if total_tvl > 0 else 0.0

    treasury_tvl = float(
        summary_df.loc[summary_df["vertical"] == "Tokenized Treasuries", "latest_tvl_usd"].sum()
    )
    kpis = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_mode": "DEMO_SYNTHETIC" if is_demo else "LIVE_DEFILLAMA",
        "tracked_protocols": int(summary_df["protocol"].nunique()),
        "total_tracked_tvl_usd": round(total_tvl, 2),
        "tokenized_treasuries_share_pct": round((treasury_tvl / total_tvl) * 100.0, 2) if total_tvl > 0 else 0.0,
        "top_protocol": str(summary_df.iloc[0]["protocol"]) if not summary_df.empty else "N/A",
        "top_protocol_share_pct": float(summary_df.iloc[0]["market_share_pct"]) if not summary_df.empty else 0.0,
    }

    return PipelineResult(
        tvl_timeseries=df,
        summary_table=summary_df,
        kpis=kpis,
        is_demo=is_demo,
    )


# Strict 3-color colorblind-safe editorial palette (Direction A: Charcoal, Deep Teal, Amber)
PALETTE_3 = {
    "Private & PayFi Credit": "#14171a",      # Deep Charcoal
    "Tokenized Treasuries": "#0f766e",        # Deep Teal
    "Tokenized Real Estate": "#d97706",       # Warm Amber
}


def _canonical_vertical(v: str) -> str:
    if "Credit" in v or "PayFi" in v:
        return "Private & PayFi Credit"
    if "Treasur" in v:
        return "Tokenized Treasuries"
    return "Tokenized Real Estate"


def render_charts(result: PipelineResult, chart_dir: Path) -> list[Path]:
    """Render 3-color colorblind-safe stacked vertical TVL chart and protocol concentration bar chart."""
    chart_dir.mkdir(parents=True, exist_ok=True)
    as_of = str(result.summary_table["latest_date"].max()) if not result.summary_table.empty else "N/A"
    suffix = " [DEMO SYNTHETIC DATA]" if result.is_demo else f" (DefiLlama API, as of {as_of})"
    saved_paths: list[Path] = []

    plt.rcParams.update(
        {
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.8,
        }
    )

    df_v = result.tvl_timeseries.copy()
    df_v["macro_vertical"] = df_v["vertical"].map(_canonical_vertical)
    pivot_v = (
        df_v.pivot_table(index="date", columns="macro_vertical", values="tvl_usd", aggfunc="sum")
        .ffill()
        .fillna(0.0)
    )
    ordered_v = [k for k in PALETTE_3 if k in pivot_v.columns]
    pivot_v = pivot_v[ordered_v]

    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    ax.stackplot(
        pivot_v.index,
        [pivot_v[col].values / 1e9 for col in ordered_v],
        labels=ordered_v,
        colors=[PALETTE_3[col] for col in ordered_v],
        alpha=0.90,
    )
    ax.set_title(f"Tracked RWA TVL by Asset Vertical{suffix}", fontsize=12.5, fontweight="bold", color="#0f172a", loc="left", pad=12)
    ax.set_ylabel("Total Value Locked (USD Billions)", fontsize=10, color="#334155")
    ax.set_xlabel("Date (UTC)", fontsize=10, color="#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", color="#e2e8f0", alpha=0.8)
    ax.legend(loc="upper left", frameon=True, facecolor="#ffffff", edgecolor="#e2e8f0", fontsize=9.5)
    fig.autofmt_xdate()
    fig.tight_layout()

    p1 = chart_dir / "rwa_tvl_growth.png"
    fig.savefig(p1, dpi=180)
    plt.close(fig)
    saved_paths.append(p1)

    summ = result.summary_table.copy()
    summ["macro_vertical"] = summ["vertical"].map(_canonical_vertical)
    summ = summ.sort_values("latest_tvl_usd", ascending=True)
    hhi_info = compute_hhi_and_top_share(summ["latest_tvl_usd"].tolist(), top_n=2)

    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    bar_colors = [PALETTE_3[v] for v in summ["macro_vertical"]]
    bars = ax.barh(summ["protocol"], summ["latest_tvl_usd"] / 1e6, color=bar_colors, alpha=0.92, height=0.62)
    for bar, share in zip(bars, summ["market_share_pct"]):
        width = bar.get_width()
        ax.text(
            width + (summ["latest_tvl_usd"].max() / 1e6) * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"${width:,.1f}M  ({share:.1f}%)",
            va="center",
            fontsize=9.5,
            color="#0f172a",
            fontweight="medium",
        )
    ax.set_xlim(0, (summ["latest_tvl_usd"].max() / 1e6) * 1.28 if not summ.empty else 1)
    ax.set_title(
        f"Protocol Concentration — HHI {hhi_info['hhi']:,.0f} | Top-2 Share {hhi_info['top_n_share_pct']:.1f}%{suffix}",
        fontsize=11.0,
        fontweight="bold",
        color="#0f172a",
        loc="left",
        pad=12,
    )
    ax.set_xlabel("TVL (USD Millions)", fontsize=10, color="#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", color="#e2e8f0", alpha=0.8)

    from matplotlib.patches import Patch
    legend_handles = [Patch(facecolor=col, label=lbl) for lbl, col in PALETTE_3.items()]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="#ffffff", edgecolor="#e2e8f0", fontsize=9)
    fig.tight_layout()

    p2 = chart_dir / "rwa_protocol_share.png"
    fig.savefig(p2, dpi=180)
    plt.close(fig)
    saved_paths.append(p2)

    return saved_paths


def run_pipeline(demo: bool = False, days: int = 365, render_cached: bool = False) -> PipelineResult:
    """Execute full ETL + analytics + export pipeline (or re-render from cached CSV)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cached_csv = DATA_DIR / "rwa_tvl_timeseries.csv"
    if render_cached and cached_csv.exists():
        raw_df = pd.read_csv(cached_csv)
        result = analyze_rwa_metrics(raw_df, is_demo=False)
        render_charts(result, CHART_DIR)
        return result

    raw_df = generate_demo_rwa_data(days=days) if demo else fetch_live_rwa_data(days=days)
    result = analyze_rwa_metrics(raw_df, is_demo=demo)

    result.tvl_timeseries.to_csv(cached_csv, index=False)
    result.summary_table.to_csv(DATA_DIR / "rwa_protocol_summary.csv", index=False)
    with open(DATA_DIR / "rwa_kpis.json", "w", encoding="utf-8") as f:
        json.dump(result.kpis, f, indent=2)

    render_charts(result, CHART_DIR)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and analyze RWA protocol TVL metrics.")
    parser.add_argument("--demo", action="store_true", help="Use offline synthetic demo data instead of DefiLlama API.")
    parser.add_argument("--render-cached", action="store_true", help="Re-render charts from cached CSV without network.")
    parser.add_argument("--days", type=int, default=365, help="Lookback window in days (default: 365).")
    args = parser.parse_args()

    res = run_pipeline(demo=args.demo, days=args.days, render_cached=args.render_cached)
    print(json.dumps(res.kpis, indent=2))
    print("\nProtocol Summary:")
    print(res.summary_table.to_string(index=False))


if __name__ == "__main__":
    main()
