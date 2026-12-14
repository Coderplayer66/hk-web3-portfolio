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
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
        "slugs": ["ondo-yield-assets", "ondo-global-markets", "ondo-finance"],
        "name": "Ondo Finance",
        "vertical": "Tokenized Treasuries",
        "search_terms": ["ondo"],
    },
    {
        "slugs": ["centrifuge", "centrifuge-protocol", "centrifuge-pools"],
        "name": "Centrifuge",
        "vertical": "Private Credit / RWA Infra",
        "search_terms": ["centrifuge"],
    },
    {
        "slugs": ["maple", "syrup"],
        "name": "Maple Finance",
        "vertical": "Institutional Credit",
        "search_terms": ["maple"],
    },
    {
        "slugs": ["openeden-tbill", "openeden-usdo", "openeden"],
        "name": "OpenEden",
        "vertical": "Tokenized Treasuries",
        "search_terms": ["openeden"],
    },
    {
        "slugs": ["backedfi", "backed-assets", "xstocks"],
        "name": "Backed Finance",
        "vertical": "Tokenized Equities & Bonds",
        "search_terms": ["backed"],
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
    """Fetch live TVL data across all configured RWA protocols with slug fallback."""
    frames: list[pd.DataFrame] = []
    cutoff = pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=days)
    directory: list[dict[str, Any]] | None = None

    for proto in TARGET_PROTOCOLS:
        fetched = pd.DataFrame()
        candidate_slugs = list(proto["slugs"])
        errors: list[str] = []

        for slug in candidate_slugs:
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
            if directory is None:
                directory = _discover_slug_map()
            terms = [t.lower() for t in proto["search_terms"]]
            matches = [
                p["slug"]
                for p in directory
                if any(term in (p.get("name", "") + " " + p.get("slug", "")).lower() for term in terms)
            ]
            for slug in matches[:5]:
                try:
                    df = fetch_defillama_protocol(slug)
                    if not df.empty:
                        fetched = df
                        break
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


def render_charts(result: PipelineResult, chart_dir: Path) -> list[Path]:
    """Render stacked area TVL chart and vertical market-share bar chart."""
    chart_dir.mkdir(parents=True, exist_ok=True)
    suffix = " [DEMO SYNTHETIC DATA]" if result.is_demo else " (Source: DefiLlama)"
    saved_paths: list[Path] = []

    pivot = result.tvl_timeseries.pivot_table(
        index="date", columns="protocol", values="tvl_usd", aggfunc="last"
    ).ffill().fillna(0.0)
    ordered_cols = list(result.summary_table["protocol"])
    pivot = pivot[[c for c in ordered_cols if c in pivot.columns]]

    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=150)
    ax.stackplot(
        pivot.index,
        [pivot[col].values / 1e6 for col in pivot.columns],
        labels=pivot.columns,
        alpha=0.88,
    )
    ax.set_title(f"Tracked RWA Protocol TVL Growth{suffix}", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Total Value Locked (USD Millions)", fontsize=10)
    ax.set_xlabel("Date", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    fig.autofmt_xdate()
    fig.tight_layout()

    p1 = chart_dir / "rwa_tvl_growth.png"
    fig.savefig(p1)
    plt.close(fig)
    saved_paths.append(p1)

    fig, ax = plt.subplots(figsize=(9.5, 4.5), dpi=150)
    summ = result.summary_table.sort_values("latest_tvl_usd", ascending=True)
    bars = ax.barh(summ["protocol"], summ["latest_tvl_usd"] / 1e6, color="#2b6cb0", alpha=0.9)
    for bar, share in zip(bars, summ["market_share_pct"]):
        width = bar.get_width()
        ax.text(
            width * 1.01,
            bar.get_y() + bar.get_height() / 2,
            f"${width:,.1f}M ({share:.1f}%)",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, (summ["latest_tvl_usd"].max() / 1e6) * 1.25 if not summ.empty else 1)
    ax.set_title(f"RWA Protocol TVL & Market Share Snapshot{suffix}", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("TVL (USD Millions)", fontsize=10)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()

    p2 = chart_dir / "rwa_protocol_share.png"
    fig.savefig(p2)
    plt.close(fig)
    saved_paths.append(p2)

    return saved_paths


def run_pipeline(demo: bool = False, days: int = 365) -> PipelineResult:
    """Execute full ETL + analytics + export pipeline."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = generate_demo_rwa_data(days=days) if demo else fetch_live_rwa_data(days=days)
    result = analyze_rwa_metrics(raw_df, is_demo=demo)

    result.tvl_timeseries.to_csv(DATA_DIR / "rwa_tvl_timeseries.csv", index=False)
    result.summary_table.to_csv(DATA_DIR / "rwa_protocol_summary.csv", index=False)
    with open(DATA_DIR / "rwa_kpis.json", "w", encoding="utf-8") as f:
        json.dump(result.kpis, f, indent=2)

    render_charts(result, CHART_DIR)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and analyze RWA protocol TVL metrics.")
    parser.add_argument("--demo", action="store_true", help="Use offline synthetic demo data instead of DefiLlama API.")
    parser.add_argument("--days", type=int, default=365, help="Lookback window in days (default: 365).")
    args = parser.parse_args()

    res = run_pipeline(demo=args.demo, days=args.days)
    print(json.dumps(res.kpis, indent=2))
    print("\nProtocol Summary:")
    print(res.summary_table.to_string(index=False))


if __name__ == "__main__":
    main()
