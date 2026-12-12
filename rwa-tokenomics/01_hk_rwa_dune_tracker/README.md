# 🏛️ Hong Kong RWA Tokenization Tracker (DuneSQL + Python Companion)

An on-chain analytics project tracking institutional **Real-World Asset (RWA)** tokenization protocols and APAC/Hong Kong-relevant stablecoin settlement flows. Built specifically to demonstrate on-chain data literacy, SQL proficiency, and institutional RWA market understanding for **Web3 Research Analyst** roles in Hong Kong.

---

## 📁 Project Structure

```text
01_hk_rwa_dune_tracker/
├── sql/
│   ├── 01_rwa_token_supply_tvl.sql        # Daily mint/burn & circulating supply (OUSG, USDY, rUSDY, CFG, MPL)
│   ├── 02_rwa_holder_concentration.sql    # Whale vs. Retail tier segmentation & Top-10 concentration
│   ├── 03_stablecoin_hk_flow_monitor.sql  # USDC/USDT net flows across labeled HK/APAC entities
│   └── 04_rwa_protocol_comparison.sql     # Permissioned vs. transferable yield ticket-size comparison
├── scripts/
│   └── fetch_rwa_metrics.py               # Live DefiLlama ETL pipeline + chart generator
├── app.py                                 # Interactive Streamlit companion dashboard
├── tests/
│   └── test_rwa_tracker.py                # Unit tests for analytics functions & SQL suite
├── data/                                  # Exported CSV & JSON KPI outputs
└── charts/                                # Generated matplotlib charts
```

---

## 🔍 Tracked Ethereum Mainnet Contracts

| Token | Protocol | Asset / Role | Contract Address |
|---|---|---|---|
| **OUSG** | Ondo Finance | Tokenized Short-Term US Treasuries (Permissioned) | `0x1b19C19393e2d034D8Ff81fb393082FcbBEE92fa` |
| **USDY** | Ondo Finance | US Dollar Yield (Accumulating) | `0x96F6eF951840721AdBF46Ac996b59E0235CB985C` |
| **rUSDY** | Ondo Finance | US Dollar Yield (Rebasing) | `0xaf37c1167910ebC994e266949387d2c7C326b879` |
| **CFG** | Centrifuge | RWA Infrastructure / Ecosystem Token | `0xcccCCCcCCC33D538DBC2EE4fEab0a7A1FF4e8A94` |
| **MPL** | Maple Finance | Legacy Governance Token | `0x33349B282065b0284d756F0577FB39c158F935e6` |

---

## 🚀 How to Run & Publish

> **2026 Platform Note:** Dune Analytics' Free Tier is now view-only (0 recurring query credits). Instead of paying for Dune Analyst credits, this project hosts the audited **DuneSQL (Trino) query suite** directly on GitHub alongside live Python ETL outputs from **DefiLlama**, an interactive **Streamlit** app, and a static **GitHub Pages** showcase (`../../docs/index.html`).

### 1. Run the Live DefiLlama Python ETL & Chart Generator
```bash
# Fetch live TVL history across Ondo, Centrifuge, Maple, OpenEden & Backed
python3 scripts/fetch_rwa_metrics.py

# Or run offline with synthetic demo data
python3 scripts/fetch_rwa_metrics.py --demo
```

### 2. Publish via GitHub Pages (Free Interactive Web Dashboard)
```bash
cd ../..
# The project site source is in docs/ and is published via GitHub Pages
# Push to GitHub and enable Settings -> Pages -> Deploy from branch: main /docs
```

### 3. Launch the Interactive Streamlit App
```bash
streamlit run app.py
```

### 4. Run Unit Tests
```bash
python3 -m unittest discover -s tests -v
```
