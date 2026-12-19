# Web3 & FinTech Data Engineering, Quantitative Research & AI Portfolio

**Live Portfolio:** https://coderplayer66.github.io/hk-web3-portfolio/  
**Author:** Zhikang Xu ([GitHub](https://github.com/Coderplayer66) · [LinkedIn](https://www.linkedin.com/in/zhikang-xu))

Reproducible static portfolio and analytical codebase covering quantitative crypto derivatives research, Hong Kong RWA & stablecoin on-chain reconciliation, OFAC SDN sanctions screening audits, and explainable industrial computer vision. Every headline figure is backed by primary data files, explicit as-of timestamps, out-of-sample or sensitivity checks, and automated unit tests.

---

## Repository Structure & Modules

| Module | Standalone Page | Core Artifacts & Verification |
|---|---|---|
| [`quant-funding-basis/`](quant-funding-basis/) | `docs/projects/funding-basis.html` | **F1:** 35 months of Binance Vision USD-M 8h funding (`19,170` settlements) & spot-futures basis across 6 contracts (`2024-01-01` to `2026-11-30`), Crowding Risk Index (`CRI`), `shift(1)` anti-lookahead carry backtest (`24 bps` RT cost), 5-config sensitivity grid, `5/5` unit tests. |
| [`rwa-tokenomics/01_hk_rwa_dune_tracker/`](rwa-tokenomics/01_hk_rwa_dune_tracker/) | `docs/projects/hk-rwa-onchain.html` | **F2:** Exact-slug DefiLlama RWA TVL pipeline (`$2.84B` across 6 protocols, `HHI = 4,407`), keyless Ethereum Mainnet JSON-RPC probe across 6 ERC-20 contracts (incl. Anchorpoint `HKDAP` HKMA `FRS01`, `95.52M` live supply), 4 Trino DuneSQL templates, 3-layer supply audit rules, `6/6` unit tests. |
| [`hk-regulatory-research/`](hk-regulatory-research/) | `docs/projects/ofac-compliance.html` | **F3:** Empirical audit of OFAC `sdn.csv` 1,000-character remarks truncation (`56.92%` silent false-negative address loss vs. `sdn.xml`), zero-dependency Keccak-256 (EIP-55) & Base58Check validator (`67/67` verified), 100-query multi-chain pipeline benchmark, 40-entity fuzzy name threshold sweep, `7/7` unit tests. |
| [`industrial-vision-qc`](https://github.com/Coderplayer66/industrial-vision-qc) *(companion repo)* | `docs/projects/industrial-vision-qc.html` | **F4:** Dual-center parallax-corrected OpenCV polar rotational-median AOI benchmarked on `800` unseen real metal pump impeller castings (`86.88%` Acc, `90.21%` F1, `~10–12 ms/img` CPU), 5-config threshold & rim-ablation sensitivity, `7/7` real-casting unit tests. |
| [`rwa-tokenomics/03_tokensim_arbitrum/`](rwa-tokenomics/03_tokensim_arbitrum/) | `docs/projects/tokensim-unlock.html` | **Index 1:** `43`-window ETH-adjusted historical ARB unlock event study (`-0.64%` avg 7d excess return, `r = -0.0797`) + 48-month, 500-path Monte Carlo overhang comparison (`ARB` linear vs. `ONDO` annual step cliffs), `5/5` unit tests. |
| [`hk-regulatory-research/`](hk-regulatory-research/) | `docs/projects/hk-regulatory-register.html` | **Index 2:** Machine-readable primary CSV registers covering all `13` SFC-licensed VATPs, `2` HKMA Cap. 656 stablecoin licensees (`FRS01`, `FRS02`), and `14` verified Cap. 615 statutory milestones through December 2026. |
| [`due-diligence-agent`](https://github.com/Coderplayer66/due-diligence-agent) *(companion repo)* | `docs/projects/due-diligence-agent.html` | **Index 3:** Two-phase parallel multi-agent company research system (`5` domain specialists + `3` peer benchmarks) with Tavily/Parallel search failover, `240s` per-agent timeout guardrails, `7/7` offline unit tests, and live Hugging Face Space. |
| [`perp-alpha`](https://github.com/Coderplayer66/perp-alpha) *(companion repo)* | `docs/projects/perp-alpha.html` | **Index 4:** 3-venue (`Binance` / `Bybit V5` / `OKX V5`) crypto perpetuals research & live paper telemetry engine — 60% cross-venue/UTA Carry + 40% low-turnover 24h CTA (`12.35×/yr` turnover), analytical Ledoit-Wolf (2004), GP-2013, Man AHL (2015), zero-lookahead perturbation proof (`1.46e-16`), SQLite WAL idempotent execution, `16/16` unit tests, and 24×7 read-only [Live Dashboard](https://coderplayer66.github.io/perp-alpha/). |
| [`QuantGuard`](https://github.com/Coderplayer66/QuantGuard) *(companion repo)* | `docs/projects/quant-guard.html` | **Index 5:** Token-authenticated, fail-closed AI trading safety gateway (`v0.3.1`, Paper default / experimental Testnet only) — serialized `PRE` + 8-lock pre-trade firewall, tiered MCP server, server-side market data, atomic idempotency, rate-limited RFC 6238 TOTP HITL, HMAC-SHA256 + Ed25519 audit anchors, `56/56` unit tests, `580` Python↔JS parity vectors, `5,000` fuzz cases, `23/23` self-authored red-team scenarios, and [Interactive Console](https://coderplayer66.github.io/QuantGuard/). |

---

## Reproducible Build & Test Commands

Requires **Python 3.12+** with `numpy>=1.26`, `pandas>=2.2`, `matplotlib>=3.9`, and `requests>=2.32`.

```bash
# 1. Run all local unit test suites (23 unit tests across 5 test files — zero API keys needed)
python3 -m unittest discover -s quant-funding-basis/tests -v
python3 rwa-tokenomics/01_hk_rwa_dune_tracker/tests/test_rwa_tracker.py
python3 -m unittest discover -s rwa-tokenomics/03_tokensim_arbitrum/tests -v
python3 hk-regulatory-research/03_*/tools/test_address_tools.py
python3 hk-regulatory-research/03_*/tools/test_sdn_screener.py

# 2. Re-run analytical pipelines & regenerate colorblind-safe PNG charts
python3 quant-funding-basis/run_analysis.py
python3 rwa-tokenomics/01_hk_rwa_dune_tracker/scripts/fetch_rwa_metrics.py --render-cached
python3 hk-regulatory-research/03_*/tools/sdn_screener.py

# 3. Rebuild complete static portfolio site (docs/index.html + 7 docs/projects/*.html)
python3 build_portfolio.py
```

### Optional Live Network Data Refresh (Keyless Public Endpoints)

```bash
# Refresh 35-month Binance Vision funding & kline panel from public AWS S3 archives
python3 quant-funding-basis/fetch_binance_vision.py --start 2024-01 --end 2026-11

# Refresh live DefiLlama RWA TVL & live Ethereum Mainnet ERC-20 contract state
python3 rwa-tokenomics/01_hk_rwa_dune_tracker/scripts/fetch_rwa_metrics.py
python3 rwa-tokenomics/01_hk_rwa_dune_tracker/scripts/probe_rwa_contracts.py
```

---

## License

MIT License — see [`LICENSE`](LICENSE). All quantitative studies represent personal historical research, not financial or legal advice.
