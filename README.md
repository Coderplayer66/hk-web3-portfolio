# 🌐 Unified Web3 Internship Portfolio — Zhikang Xu (PolyU)

- **Live Portfolio Showcase (GitHub Pages):** https://coderplayer66.github.io/hk-web3-portfolio/
- **GitHub Repository:** https://github.com/Coderplayer66/hk-web3-portfolio

All three Web3 project tracks are consolidated under `/Users/liuxingdeyun/HKSMC/CV/web3_portfolio/`:

```text
web3_portfolio/
├── README.md                              # Master index & submission guide
├── resumes_by_role/                       # 4 role-tailored 1-page A4 Web3 resumes (PDF + MD)
├── track1_rwa_and_tokenomics/             # Track 1: On-Chain RWA, Research & Tokenomics
│   ├── 01_hk_rwa_dune_tracker/            # DuneSQL (4 queries) + DefiLlama ETL + Streamlit
│   ├── 02_hk_rwa_research_report/         # "From Factory Floor to Blockchain" (~4,500-word report)
│   └── 03_tokensim_arbitrum/              # Arbitrum (ARB) Tokenomics & Monte Carlo Simulator
├── track2_hk_regulatory_v8/               # Track 2: HK Regulatory & Forensic Data Samples (v8 frozen + v9 upgraded)
│   ├── v8/                                # Frozen v8 snapshot
│   ├── v9/                                # Upgraded v9 (67/67 multi-chain check, RPC probe, chart + submission_pack/)
│   └── 三个Web3项目样板_v8.zip             # Frozen v8 archive snapshot
└── track3_hex_trust_sales_support/        # Track 3: Institutional Custody Sales Support Samples
    ├── Zhikang-Xu-Hex-Trust-Resume.pdf    # Latest tailored resume (Nov 30)
    ├── Institutional-Sales-Workbook.xlsx  # 12-account pipeline, pivot table & CRM handoff
    ├── Institutional-Custody-Sales-Brief.pdf
    ├── Brokerage-Custody-Demo-Agenda.pdf
    └── Portfolio-Review.md
```

---

## 🎯 How to Pick Attachments by Target Role

| Target Role | Recommended Core Materials | What to Omit When Sending Externally |
|---|---|---|
| **Web3 Research Analyst / RWA / Tokenomics** | `track1_rwa_and_tokenomics/` (Dune dashboard + RWA report + TokenSim) + `track2_hk_regulatory_v8/v8/Data-Check-Note.pdf` | Internal logs (`交接文件.md`, `任务日志_本版副本.md`, `Portfolio-Review.md`) |
| **HK Licensed VATP Compliance / Regulatory Data** | `track2_hk_regulatory_v8/v8/01_香港虚拟资产公开生态图/一页英文摘要.pdf` + `02_香港虚拟资产监管公开动态摘要/周报_2026-12-02.pdf` + `Data-Check-Note.pdf` | Same as above + unfinished `03_公开来源钱包标签与证据包/` full pack |
| **Institutional Custody BD / Sales Support** | `track3_hex_trust_sales_support/` (`Institutional-Sales-Workbook.xlsx`, `Institutional-Custody-Sales-Brief.pdf`, `Brokerage-Custody-Demo-Agenda.pdf`) + `track2` regulatory digest | Older resume drafts (`Zhikang-Xu-Sales-Support.*`, `Zhikang-Xu-Projects-First.*`) and `Portfolio-Review.md` |

---

## ✅ Quick Verification Commands

```bash
# Track 1 — Project 1 (Dune Tracker companion)
cd track1_rwa_and_tokenomics/01_hk_rwa_dune_tracker
python3 -m unittest discover -s tests -v

# Track 1 — Project 3 (TokenSim)
cd ../03_tokensim_arbitrum
python3 -m unittest discover -s tests -v

# Track 2 — OFAC field count verification (does not require external packages)
cd ../../track2_hk_regulatory_v8/v8/03_公开来源钱包标签与证据包/tools
python3 ofac_field_count.py
```

> **Note:** `track3_hex_trust_sales_support/` is a clean copy preserving the original folder at `/Users/liuxingdeyun/HKSMC/Projects/Web3/Applications/Hex-Trust-Sales-Support` untouched.
