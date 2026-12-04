# 🪙 TokenSim — Multi-Token (`ARB` & `ONDO`) Tokenomics Simulation Engine

A quantitative Python simulation engine modeling **Arbitrum (`ARB`)** and **Ondo Finance (`ONDO`)** token supply emissions, differential insider vs. ecosystem sell pressure, ETH-relative unlock backtests, and Monte Carlo price absorption across four market regimes.

---

## 📁 Key Upgrades
- **Multi-Token Engine (`ARB` vs. `ONDO`):** Contrasts an L2 monthly-linear vesting curve (`ARB`: 1-year cliff + 36m linear) against an RWA protocol annual step-cliff curve (`ONDO`: 10B max supply, Jan 2024 TGE, annual step tranches).
- **Differential Sell-Pressure Weighting:** Separates direct insider overhang (`Team + Investors`, default weight `0.70`) from ecosystem/DAO grant disbursements (`0.30`).
- **ETH-Beta Excess-Return Event Study:** Computes 14-day post-unlock returns relative to `ETH` benchmark (`raw_return - eth_return`) and volume surge ratios via live CoinGecko API (`--live-calibration`) or offline synthetic benchmark mode.

---

## 🚀 How to Run

```bash
# 1. Offline batch simulation & cross-token charts
python3 run_simulation.py

# 2. Live CoinGecko ARB + ETH historical backtest (requires internet)
python3 run_simulation.py --live-calibration

# 3. Interactive Streamlit dashboard
streamlit run app.py

# 4. Run unit tests
python3 -m unittest discover -s tests -v
```
