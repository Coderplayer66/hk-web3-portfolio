"""Event-study & ETH-Beta excess-return calibration module for TokenSim.

Supports free, multi-year daily historical market data via Binance Public Spot
Data API (`data-api.binance.vision`) with fallback to `api.binance.com` and
CoinGecko's free 365-day endpoint.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import requests

BINANCE_SYMBOLS = {
    "arbitrum": "ARBUSDT",
    "ARB": "ARBUSDT",
    "ondo-finance": "ONDOUSDT",
    "ONDO": "ONDOUSDT",
    "ethereum": "ETHUSDT",
    "ETH": "ETHUSDT",
}


def fetch_binance_public_history(
    symbol: str = "ARBUSDT",
    start_date: str = "2023-03-23",
    timeout: int = 15,
) -> pd.DataFrame:
    """Fetch full daily historical OHLCV from Binance public market-data endpoints (no API key)."""
    start_ms = int(pd.Timestamp(start_date, tz="UTC").timestamp() * 1000)
    endpoints = [
        "https://data-api.binance.vision/api/v3/klines",
        "https://api.binance.com/api/v3/klines",
    ]

    last_err: Exception | None = None
    for base_url in endpoints:
        try:
            all_rows: list[list] = []
            cursor_ms = start_ms
            while True:
                params = {
                    "symbol": symbol,
                    "interval": "1d",
                    "startTime": cursor_ms,
                    "limit": 1000,
                }
                resp = requests.get(base_url, params=params, timeout=timeout)
                resp.raise_for_status()
                batch = resp.json()
                if not batch:
                    break
                all_rows.extend(batch)
                if len(batch) < 1000:
                    break
                cursor_ms = int(batch[-1][0]) + 86_400_000

            if not all_rows:
                continue
            df = pd.DataFrame(
                {
                    "date": pd.to_datetime([int(r[0]) for r in all_rows], unit="ms", utc=True).tz_localize(None).normalize(),
                    "price_usd": [float(r[4]) for r in all_rows],
                    "volume_usd": [float(r[7]) for r in all_rows],
                }
            )
            return df.drop_duplicates("date").sort_values("date").reset_index(drop=True)
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"Failed to fetch Binance public klines for {symbol}: {last_err}")


def fetch_coingecko_history(coin_id: str = "arbitrum", days: int = 365, timeout: int = 20) -> pd.DataFrame:
    """Fetch daily historical price & volume from CoinGecko free tier (capped at 365 days)."""
    capped_days = min(int(days), 365)
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {"vs_currency": "usd", "days": capped_days, "interval": "daily"}
    resp = requests.get(url, params=params, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    prices = pd.DataFrame(payload["prices"], columns=["ts_ms", "price_usd"])
    volumes = pd.DataFrame(payload["total_volumes"], columns=["ts_ms", "volume_usd"])
    df = prices.merge(volumes, on="ts_ms", how="left")
    df["date"] = pd.to_datetime(df["ts_ms"], unit="ms", utc=True).dt.tz_localize(None).dt.normalize()
    return df[["date", "price_usd", "volume_usd"]].drop_duplicates("date").sort_values("date").reset_index(drop=True)


def fetch_market_history(coin_id_or_symbol: str = "arbitrum", start_date: str = "2023-03-23") -> pd.DataFrame:
    """Fetch multi-year daily market history via Binance Public Data API, falling back to CoinGecko (365d)."""
    binance_sym = BINANCE_SYMBOLS.get(coin_id_or_symbol)
    if binance_sym:
        try:
            return fetch_binance_public_history(symbol=binance_sym, start_date=start_date)
        except Exception:
            pass
    return fetch_coingecko_history(coin_id=coin_id_or_symbol, days=365)


def fetch_coingecko_arb_history(days: int = 365, timeout: int = 15) -> pd.DataFrame:
    """Backward-compatible helper for fetching ARB daily history."""
    return fetch_coingecko_history(coin_id="arbitrum", days=days, timeout=timeout)


def compute_unlock_event_study(
    price_df: pd.DataFrame,
    schedule_df: pd.DataFrame,
    forward_days: int = 14,
    benchmark_df: pd.DataFrame | None = None,
) -> tuple[dict[str, float | int], pd.DataFrame]:
    """Measure raw and benchmark-adjusted (ETH-relative) returns across unlock windows."""
    p = price_df.copy()
    p["date"] = pd.to_datetime(p["date"]).dt.normalize()
    p = p.sort_values("date").reset_index(drop=True)

    b = None
    if benchmark_df is not None and not benchmark_df.empty:
        b = benchmark_df.copy()
        b["date"] = pd.to_datetime(b["date"]).dt.normalize()
        b = b.sort_values("date").reset_index(drop=True)

    s = schedule_df[schedule_df["month_idx"] >= 1].copy()
    s["date"] = pd.to_datetime(s["date"]).dt.normalize()

    event_rows: list[dict] = []
    min_d, max_d = p["date"].min(), p["date"].max()

    for _, row in s.iterrows():
        u_date = row["date"]
        if float(row.get("monthly_unlock_total", 0.0)) <= 0:
            continue
        if u_date < min_d or u_date + pd.Timedelta(days=forward_days) > max_d:
            continue

        start_slice = p[p["date"] >= u_date]
        end_slice = p[p["date"] >= u_date + pd.Timedelta(days=forward_days)]
        if start_slice.empty or end_slice.empty:
            continue

        p0 = float(start_slice.iloc[0]["price_usd"])
        p1 = float(end_slice.iloc[0]["price_usd"])
        window = p[(p["date"] >= u_date) & (p["date"] <= u_date + pd.Timedelta(days=forward_days))]
        min_p = float(window["price_usd"].min())
        if p0 <= 0:
            continue

        raw_ret_pct = ((p1 / p0) - 1.0) * 100.0
        max_dd_pct = ((min_p / p0) - 1.0) * 100.0

        vol_surge = 1.0
        if "volume_usd" in p.columns:
            pre_win = p[(p["date"] >= u_date - pd.Timedelta(days=14)) & (p["date"] < u_date)]
            if not pre_win.empty and float(pre_win["volume_usd"].mean()) > 0:
                vol_surge = float(window["volume_usd"].mean() / pre_win["volume_usd"].mean())

        bench_ret_pct = 0.0
        if b is not None:
            bs = b[b["date"] >= u_date]
            be = b[b["date"] >= u_date + pd.Timedelta(days=forward_days)]
            if not bs.empty and not be.empty and float(bs.iloc[0]["price_usd"]) > 0:
                bench_ret_pct = ((float(be.iloc[0]["price_usd"]) / float(bs.iloc[0]["price_usd"])) - 1.0) * 100.0

        excess_ret_pct = raw_ret_pct - bench_ret_pct
        event_rows.append(
            {
                "month_idx": int(row["month_idx"]),
                "unlock_date": u_date.strftime("%Y-%m-%d"),
                "unlock_overhang_pct": round(float(row["unlock_overhang_pct"]), 2),
                "weighted_sell_overhang_pct": round(float(row.get("weighted_sell_overhang_pct", row["unlock_overhang_pct"])), 2),
                "raw_fwd_return_pct": round(raw_ret_pct, 2),
                "benchmark_fwd_return_pct": round(bench_ret_pct, 2),
                "excess_return_vs_eth_pct": round(excess_ret_pct, 2),
                "window_max_drawdown_pct": round(max_dd_pct, 2),
                "volume_surge_ratio": round(vol_surge, 2),
            }
        )

    events_df = pd.DataFrame(event_rows)
    if len(events_df) < 3:
        return (
            {
                "event_count": len(events_df),
                "corr_overhang_vs_raw_return": 0.0,
                "corr_overhang_vs_excess_return": 0.0,
                "avg_raw_fwd_return_pct": 0.0,
                "avg_excess_return_vs_eth_pct": 0.0,
                "avg_window_max_drawdown_pct": 0.0,
            },
            events_df,
        )

    corr_raw = float(np.corrcoef(events_df["unlock_overhang_pct"], events_df["raw_fwd_return_pct"])[0, 1])
    corr_ex = float(np.corrcoef(events_df["unlock_overhang_pct"], events_df["excess_return_vs_eth_pct"])[0, 1])
    return (
        {
            "event_count": int(len(events_df)),
            "corr_overhang_vs_raw_return": 0.0 if np.isnan(corr_raw) else round(corr_raw, 4),
            "corr_overhang_vs_excess_return": 0.0 if np.isnan(corr_ex) else round(corr_ex, 4),
            "avg_raw_fwd_return_pct": round(float(events_df["raw_fwd_return_pct"].mean()), 2),
            "avg_excess_return_vs_eth_pct": round(float(events_df["excess_return_vs_eth_pct"].mean()), 2),
            "avg_window_max_drawdown_pct": round(float(events_df["window_max_drawdown_pct"].mean()), 2),
        },
        events_df,
    )


def generate_daily_series_from_mc_path(
    monthly_dates: pd.Series,
    monthly_prices: np.ndarray,
    seed: int = 101,
) -> pd.DataFrame:
    """Interpolate a daily simulated price series from a monthly Monte Carlo trajectory."""
    rng = np.random.default_rng(seed)
    start = pd.to_datetime(monthly_dates.iloc[0])
    end = pd.to_datetime(monthly_dates.iloc[-1])
    daily_dates = pd.date_range(start=start, end=end, freq="D")

    month_days = (pd.to_datetime(monthly_dates) - start).dt.days.values
    target_days = (daily_dates - start).days.values
    base_interp = np.interp(target_days, month_days, monthly_prices)
    daily_noise = np.exp(rng.normal(0.0, 0.018, size=len(daily_dates)))
    volumes = rng.uniform(80e6, 220e6, size=len(daily_dates))
    return pd.DataFrame({"date": daily_dates, "price_usd": base_interp * daily_noise, "volume_usd": volumes})
