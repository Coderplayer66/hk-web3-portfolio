"""Fetch multi-year 8h funding rates and daily spot/perp klines from Binance Vision.

Uses official public AWS S3 archives at https://data.binance.vision (no API key):
  - USD-M Futures monthly fundingRate CSVs
  - USD-M Futures monthly 1d klines CSVs
  - Spot monthly 1d klines CSVs

Universe (fixed 6 large-cap liquid contracts):
    BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, DOGEUSDT

Usage:
    python3 fetch_binance_vision.py --start 2024-01 --end 2026-11
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import zipfile

import pandas as pd
import requests

BASE_URL = "https://data.binance.vision/data"
UNIVERSE = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
DATA_DIR = Path(__file__).resolve().parent / "data"


def month_range(start_ym: str, end_ym: str) -> list[str]:
    sy, sm = map(int, start_ym.split("-"))
    ey, em = map(int, end_ym.split("-"))
    months: list[str] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def _download_zip_csv(url: str) -> pd.DataFrame | None:
    resp = requests.get(url, timeout=20)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_name = zf.namelist()[0]
        raw = zf.read(csv_name)
    # Detect whether header row is present (Binance Vision funding has header; klines vary by year)
    first_line = raw.splitlines()[0].decode("utf-8", errors="ignore")
    has_header = any(ch.isalpha() for ch in first_line.split(",")[0])
    if has_header:
        return pd.read_csv(io.BytesIO(raw))
    return pd.read_csv(io.BytesIO(raw), header=None)


def _fetch_one(kind: str, symbol: str, ym: str) -> tuple[str, str, str, pd.DataFrame | None]:
    if kind == "funding":
        url = f"{BASE_URL}/futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{ym}.zip"
    elif kind == "perp_1d":
        url = f"{BASE_URL}/futures/um/monthly/klines/{symbol}/1d/{symbol}-1d-{ym}.zip"
    elif kind == "spot_1d":
        url = f"{BASE_URL}/spot/monthly/klines/{symbol}/1d/{symbol}-1d-{ym}.zip"
    else:
        raise ValueError(kind)
    return kind, symbol, ym, _download_zip_csv(url)


def _normalize_timestamp_ms(series: pd.Series) -> pd.Series:
    """Binance Spot switched to microseconds in 2025+; normalize all timestamps to ms."""
    vals = pd.to_numeric(series, errors="coerce")
    return vals.where(vals < 10**14, vals // 1000).astype("int64")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Binance Vision multi-year funding + spot/perp data.")
    parser.add_argument("--start", default="2024-01", help="Start YYYY-MM (default: 2024-01)")
    parser.add_argument("--end", default="2026-11", help="End YYYY-MM (default: 2026-11)")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    months = month_range(args.start, args.end)
    jobs = [(kind, sym, ym) for sym in UNIVERSE for ym in months for kind in ("funding", "perp_1d", "spot_1d")]

    collected: dict[tuple[str, str], list[pd.DataFrame]] = {(k, s): [] for s in UNIVERSE for k in ("funding", "perp_1d", "spot_1d")}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(_fetch_one, k, s, ym) for k, s, ym in jobs]
        for fut in as_completed(futs):
            kind, sym, ym, df = fut.result()
            if df is not None and not df.empty:
                collected[(kind, sym)].append(df)

    all_funding: list[pd.DataFrame] = []
    all_daily: list[pd.DataFrame] = []

    for sym in UNIVERSE:
        short_sym = sym.replace("USDT", "")
        # 1. Funding rates
        f_list = collected[("funding", sym)]
        if not f_list:
            raise RuntimeError(f"No funding data downloaded for {sym}")
        f_raw = pd.concat(f_list, ignore_index=True)
        # Standard columns: calc_time, funding_interval_hours, last_funding_rate
        f_df = pd.DataFrame(
            {
                "symbol": short_sym,
                "contract": sym,
                "funding_time_ms": _normalize_timestamp_ms(f_raw.iloc[:, 0]),
                "funding_rate": pd.to_numeric(f_raw.iloc[:, -1], errors="coerce"),
            }
        ).dropna()
        f_df = f_df.drop_duplicates(subset=["symbol", "funding_time_ms"]).sort_values("funding_time_ms")
        f_df["date"] = pd.to_datetime(f_df["funding_time_ms"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
        all_funding.append(f_df)

        daily_f = (
            f_df.groupby("date", as_index=False)
            .agg(funding_daily=("funding_rate", "sum"), funding_settlements=("funding_rate", "count"))
        )

        # 2. Spot & Perp 1d klines
        def _parse_klines(df_list: list[pd.DataFrame], prefix: str) -> pd.DataFrame:
            raw = pd.concat(df_list, ignore_index=True)
            out = pd.DataFrame(
                {
                    "open_time_ms": _normalize_timestamp_ms(raw.iloc[:, 0]),
                    f"{prefix}_open": pd.to_numeric(raw.iloc[:, 1], errors="coerce"),
                    f"{prefix}_high": pd.to_numeric(raw.iloc[:, 2], errors="coerce"),
                    f"{prefix}_low": pd.to_numeric(raw.iloc[:, 3], errors="coerce"),
                    f"{prefix}_close": pd.to_numeric(raw.iloc[:, 4], errors="coerce"),
                    f"{prefix}_vol_quote": pd.to_numeric(raw.iloc[:, 7], errors="coerce"),
                }
            ).dropna()
            out["date"] = pd.to_datetime(out["open_time_ms"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
            return out.drop_duplicates(subset=["date"]).sort_values("date")

        spot_df = _parse_klines(collected[("spot_1d", sym)], "spot")
        perp_df = _parse_klines(collected[("perp_1d", sym)], "perp")

        merged = (
            spot_df[["date", "spot_close", "spot_vol_quote"]]
            .merge(perp_df[["date", "perp_close", "perp_vol_quote"]], on="date", how="inner")
            .merge(daily_f, on="date", how="inner")
            .sort_values("date")
        )
        merged["symbol"] = short_sym
        merged["basis_bps"] = ((merged["perp_close"] - merged["spot_close"]) / merged["spot_close"]) * 10000.0
        merged["annualized_funding_pct"] = merged["funding_daily"] * 365.0 * 100.0
        all_daily.append(merged)
        print(
            f"[Binance Vision] {short_sym:4s}: {len(f_df):4d} funding obs | "
            f"{len(merged):4d} aligned daily rows ({merged['date'].min()} to {merged['date'].max()})"
        )

    funding_df = pd.concat(all_funding, ignore_index=True).sort_values(["symbol", "funding_time_ms"])
    daily_df = pd.concat(all_daily, ignore_index=True).sort_values(["symbol", "date"])

    # Align exact common window across all 6 contracts
    common_start = daily_df.groupby("symbol")["date"].min().max()
    common_end = daily_df.groupby("symbol")["date"].max().min()
    daily_df = daily_df[(daily_df["date"] >= common_start) & (daily_df["date"] <= common_end)].copy()
    funding_df = funding_df[(funding_df["date"] >= common_start) & (funding_df["date"] <= common_end)].copy()

    # Keep daily panel compact for git (~600 KB); save summary of 8h funding rather than bloated 20k raw rows
    daily_df.to_csv(DATA_DIR / "binance_daily_panel.csv", index=False)

    meta = {
        "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "Binance Vision Public Archive (https://data.binance.vision — USD-M Futures fundingRate + 1d klines, Spot 1d klines)",
        "universe": [s.replace("USDT", "") for s in UNIVERSE],
        "date_start": common_start,
        "date_end": common_end,
        "trading_days": int(daily_df["date"].nunique()),
        "total_asset_days": int(len(daily_df)),
        "total_8h_funding_obs": int(len(funding_df)),
        "missing_day_cells": int(daily_df["date"].nunique() * len(UNIVERSE) - len(daily_df)),
    }
    (DATA_DIR / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("Saved Binance Vision dataset:", json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
