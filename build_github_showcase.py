"""Build a zero-cost, self-contained GitHub Pages interactive showcase (`docs/index.html`).

Replaces paid Dune Analytics hosting and defunct Mirror.xyz login with a single
static web portfolio deployable for free on GitHub Pages (`main /docs`).

Usage:
    python3 build_github_showcase.py
"""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"

T1_P1 = ROOT / "track1_rwa_and_tokenomics" / "01_hk_rwa_dune_tracker"
T1_P2 = ROOT / "track1_rwa_and_tokenomics" / "02_hk_rwa_research_report"
T1_P3 = ROOT / "track1_rwa_and_tokenomics" / "03_tokensim_arbitrum"
T2_V9 = ROOT / "track2_hk_regulatory_v8" / "v9"
T3_HT = ROOT / "track3_hex_trust_sales_support"


def _read_json(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    if not path.exists():
        return [], []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return [], []
    return rows[0], rows[1:]


def _html_table(headers: list[str], rows: list[list[str]]) -> str:
    if not headers:
        return "<p class='muted'>No data file found yet.</p>"
    th = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    trs = []
    for r in rows:
        tds = "".join(f"<td>{html.escape(c)}</td>" for c in r)
        trs.append(f"<tr>{tds}</tr>")
    return f"<div class='table-wrap'><table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>"


def _copy_if_exists(src: Path, dest_name: str) -> str:
    if src.exists():
        ASSETS.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, ASSETS / dest_name)
        return f"assets/{dest_name}"
    return ""


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)

    # Copy charts & PDFs into docs/assets/
    c_rwa_growth = _copy_if_exists(T1_P1 / "charts" / "rwa_tvl_growth.png", "rwa_tvl_growth.png")
    c_rwa_share = _copy_if_exists(T1_P1 / "charts" / "rwa_protocol_share.png", "rwa_protocol_share.png")
    c_gba_econ = _copy_if_exists(T1_P2 / "charts" / "gba_receivable_unit_economics.png", "gba_receivable_unit_economics.png")
    c_hk_stack = _copy_if_exists(T1_P2 / "charts" / "hk_rwa_architecture_stack.png", "hk_rwa_architecture_stack.png")
    c_arb_vest = _copy_if_exists(T1_P3 / "charts" / "arb_vesting_schedule.png", "arb_vesting_schedule.png")
    c_arb_mc = _copy_if_exists(T1_P3 / "charts" / "arb_monte_carlo_fan.png", "arb_monte_carlo_fan.png")
    c_arb_ondo = _copy_if_exists(T1_P3 / "charts" / "arb_vs_ondo_overhang.png", "arb_vs_ondo_overhang.png")
    c_sfc_chart = _copy_if_exists(T2_V9 / "01_香港虚拟资产公开生态图" / "charts" / "sfc_vatp_and_stablecoin_snapshot.png", "sfc_vatp_and_stablecoin_snapshot.png")

    pdf_v9_1 = _copy_if_exists(T2_V9 / "submission_pack" / "01_HK_Virtual_Asset_Ecosystem_Brief.pdf", "01_HK_Virtual_Asset_Ecosystem_Brief.pdf")
    pdf_v9_2 = _copy_if_exists(T2_V9 / "submission_pack" / "02_HK_Regulatory_BiWeekly_Digest.pdf", "02_HK_Regulatory_BiWeekly_Digest.pdf")
    pdf_v9_3 = _copy_if_exists(T2_V9 / "submission_pack" / "03_Data_Verification_Note.pdf", "03_Data_Verification_Note.pdf")
    pdf_ht_brief = _copy_if_exists(T3_HT / "Institutional-Custody-Sales-Brief_v2.pdf", "Institutional-Custody-Sales-Brief_v2.pdf")
    pdf_ht_demo = _copy_if_exists(T3_HT / "Brokerage-Custody-Demo-Agenda.pdf", "Brokerage-Custody-Demo-Agenda.pdf")

    # Read data payloads
    rwa_kpis = _read_json(T1_P1 / "data" / "rwa_kpis.json")
    rwa_h, rwa_rows = _read_csv(T1_P1 / "data" / "rwa_protocol_summary.csv")
    sim_sum = _read_json(T1_P3 / "data" / "simulation_summary.json")
    sc_h, sc_rows = _read_csv(T1_P3 / "data" / "arb_scenario_comparison.csv")
    av_h, av_rows = _read_csv(T1_P3 / "data" / "arb_vs_ondo_comparison.csv")

    hkdap_probe_path = T2_V9 / "03_公开来源钱包标签与证据包" / "tools" / "hkdap_live_probe.json"
    hkdap_probe = _read_json(hkdap_probe_path)

    sql_blocks = []
    for sql_file in sorted((T1_P1 / "sql").glob("*.sql")):
        sql_text = html.escape(sql_file.read_text(encoding="utf-8"))
        sql_blocks.append(f"<details><summary>{html.escape(sql_file.name)}</summary><pre><code>{sql_text}</code></pre></details>")

    tvl_val = rwa_kpis.get("total_tracked_tvl_usd", 0.0)
    tvl_str = f"${tvl_val / 1e9:,.2f}B" if tvl_val >= 1e9 else f"${tvl_val / 1e6:,.1f}M"
    data_mode = rwa_kpis.get("data_mode", "N/A")
    event_mode = sim_sum.get("event_study_mode", "N/A")

    hkdap_card = (
        f"<pre><code>{html.escape(json.dumps(hkdap_probe, indent=2, ensure_ascii=False))}</code></pre>"
        if hkdap_probe
        else "<p class='muted'>Run <code>python3 onchain_contract_probe.py --out hkdap_live_probe.json</code> locally to embed live Ethereum mainnet probe output here.</p>"
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Zhikang Xu — Hong Kong Web3 Research, Data &amp; Custody Portfolio</title>
  <style>
    :root {{ --bg:#f8fafc; --card:#ffffff; --text:#1a202c; --muted:#4a5568; --accent:#0f4c3a; --navy:#1a365d; --border:#e2e8f0; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }}
    header {{ background:linear-gradient(135deg, #1a365d, #0f4c3a); color:#fff; padding:2.5rem 1.5rem; }}
    .wrap {{ max-width:1100px; margin:0 auto; padding:0 1rem; }}
    h1 {{ margin:0 0 .4rem; font-size:1.9rem; }}
    .subtitle {{ opacity:.92; font-size:1rem; max-width:800px; }}
    nav {{ display:flex; flex-wrap:wrap; gap:.6rem; margin-top:1.2rem; }}
    nav a {{ background:rgba(255,255,255,.15); color:#fff; text-decoration:none; padding:.45rem .9rem; border-radius:6px; font-size:.9rem; font-weight:600; }}
    nav a:hover {{ background:rgba(255,255,255,.28); }}
    main {{ padding:2rem 0 4rem; }}
    section {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:1.5rem; margin-bottom:1.6rem; box-shadow:0 1px 3px rgba(0,0,0,.04); }}
    h2 {{ margin-top:0; color:var(--navy); border-bottom:2px solid var(--border); padding-bottom:.5rem; font-size:1.3rem; }}
    h3 {{ color:var(--accent); font-size:1.05rem; margin-top:1.2rem; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:1rem; margin:1rem 0; }}
    .kpi {{ background:#f1f5f9; padding:.9rem 1rem; border-radius:8px; border-left:4px solid var(--accent); }}
    .kpi .lbl {{ font-size:.78rem; color:var(--muted); text-transform:uppercase; font-weight:600; }}
    .kpi .val {{ font-size:1.35rem; font-weight:700; color:var(--text); margin-top:.2rem; }}
    .grid-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:1rem; margin:1rem 0; }}
    img {{ width:100%; height:auto; border:1px solid var(--border); border-radius:6px; }}
    .table-wrap {{ overflow-x:auto; margin:.8rem 0; }}
    table {{ width:100%; border-collapse:collapse; font-size:.86rem; }}
    th, td {{ border:1px solid var(--border); padding:.5rem .65rem; text-align:left; }}
    th {{ background:var(--navy); color:#fff; }}
    tr:nth-child(even) {{ background:#f8fafc; }}
    details {{ margin:.6rem 0; border:1px solid var(--border); border-radius:6px; padding:.5rem .8rem; background:#f8fafc; }}
    summary {{ cursor:pointer; font-weight:600; color:var(--navy); }}
    pre {{ overflow-x:auto; background:#0f172a; color:#e2e8f0; padding:.9rem; border-radius:6px; font-size:.8rem; }}
    .btn-row {{ display:flex; flex-wrap:wrap; gap:.6rem; margin-top:.8rem; }}
    .btn {{ display:inline-block; background:var(--accent); color:#fff; text-decoration:none; padding:.45rem .85rem; border-radius:6px; font-size:.86rem; font-weight:600; }}
    .muted {{ color:var(--muted); font-size:.88rem; }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <h1>Zhikang Xu — Hong Kong Web3 Research, Data &amp; Custody Portfolio</h1>
      <div class="subtitle">
        MSc in Smart Manufacturing (The Hong Kong Polytechnic University) · BEng in Metallic Materials Engineering · 2+ Years B2B Engineering &amp; Pre-Sales Reporting
      </div>
      <nav>
        <a href="#rwa-tracker">1. RWA &amp; HKDAP Analytics</a>
        <a href="#rwa-report">2. HK RWA &amp; GBA Report</a>
        <a href="#tokensim">3. TokenSim (ARB vs ONDO)</a>
        <a href="#hk-reg">4. HK Regulatory &amp; Forensics (v9)</a>
        <a href="#custody">5. Custody Sales Enablement</a>
      </nav>
    </div>
  </header>

  <main class="wrap">
    <section id="rwa-tracker">
      <h2>1. Hong Kong RWA &amp; Stablecoin On-Chain Tracker (DefiLlama ETL + DuneSQL)</h2>
      <p class="muted">Mode: <strong>{html.escape(str(data_mode))}</strong> · Generated: {html.escape(str(rwa_kpis.get("generated_at_utc", "N/A")))} · Queries hosted natively on GitHub (DuneSQL / Trino compatible; zero paywall dependency).</p>
      <div class="kpis">
        <div class="kpi"><div class="lbl">Tracked RWA TVL</div><div class="val">{html.escape(tvl_str)}</div></div>
        <div class="kpi"><div class="lbl">Protocols Tracked</div><div class="val">{html.escape(str(rwa_kpis.get("tracked_protocols", 0)))}</div></div>
        <div class="kpi"><div class="lbl">Leading Protocol</div><div class="val">{html.escape(str(rwa_kpis.get("top_protocol", "N/A")))}</div></div>
        <div class="kpi"><div class="lbl">HKDAP Contract</div><div class="val" style="font-size:.95rem">0x8762...6cA (FRS01)</div></div>
      </div>
      {_html_table(rwa_h, rwa_rows)}
      <div class="grid-2">
        {f'<img src="{c_rwa_growth}" alt="RWA TVL Growth" />' if c_rwa_growth else ''}
        {f'<img src="{c_rwa_share}" alt="RWA Protocol Share" />' if c_rwa_share else ''}
      </div>
      <h3>DuneSQL (Trino) Query Suite</h3>
      {''.join(sql_blocks)}
    </section>

    <section id="rwa-report">
      <h2>2. "From Factory Floor to Blockchain": Hong Kong's RWA Landscape (2026–2027)</h2>
      <p>Institutional research report (~4,500 words) combining HKMA Project Ensemble (<code>EnsembleTX</code> 24/7 CeBM DvP), Cap. 656 stablecoins (<code>FRS01</code> Anchorpoint public ETH vs. <code>FRS02</code> HSBC private DLT), SFC 24/7 digital public funds, and an engineering-finance <strong>HK$5M GBA titanium-alloy receivable</strong> unit economics model (~155 bps modeled cost reduction, 10–14d → T+0–1d).</p>
      <div class="grid-2">
        {f'<img src="{c_hk_stack}" alt="HK Tokenized Architecture Stack" />' if c_hk_stack else ''}
        {f'<img src="{c_gba_econ}" alt="GBA Receivable Unit Economics" />' if c_gba_econ else ''}
      </div>
    </section>

    <section id="tokensim">
      <h2>3. TokenSim — Multi-Token (ARB &amp; ONDO) Tokenomics &amp; Monte Carlo Engine</h2>
      <p class="muted">Event Study Mode: <strong>{html.escape(str(event_mode))}</strong> · Differential sell weights: Insider <code>0.70</code> vs. DAO/Ecosystem <code>0.30</code> · 500 Monte Carlo paths per regime.</p>
      <h3>ARB (Linear Post-Cliff) vs. ONDO (Annual Step Cliffs)</h3>
      {_html_table(av_h, av_rows)}
      <h3>ARB 4-Regime Stress Test</h3>
      {_html_table(sc_h, sc_rows)}
      <div class="grid-2">
        {f'<img src="{c_arb_vest}" alt="ARB Vesting Schedule" />' if c_arb_vest else ''}
        {f'<img src="{c_arb_ondo}" alt="ARB vs ONDO Overhang" />' if c_arb_ondo else ''}
        {f'<img src="{c_arb_mc}" alt="ARB Monte Carlo Fan" />' if c_arb_mc else ''}
      </div>
    </section>

    <section id="hk-reg">
      <h2>4. Hong Kong Regulatory Perimeter, OFAC Audit &amp; 67/67 Multi-Chain Validation (v9)</h2>
      <p>Audited 13 SFC-licensed VATPs (cross-checked against SFC Public Register SFO vs. AMLO dates), 2 HKMA Cap. 656 stablecoin licensees, Cap. 615 dealing/custody amendment bill, OFAC <code>sdn.csv</code> 1,000-char truncation vs. <code>sdn.xml</code>, and passed <strong>67/67</strong> ETH/BTC/TRX/USDT cryptographic checks.</p>
      {f'<img src="{c_sfc_chart}" alt="HK SFC VATP and Stablecoin Perimeter" style="max-width:780px" />' if c_sfc_chart else ''}
      <h3>HKDAP Mainnet Contract Probe Output</h3>
      {hkdap_card}
      <div class="btn-row">
        {f'<a class="btn" href="{pdf_v9_1}" target="_blank">PDF: HK Ecosystem Brief</a>' if pdf_v9_1 else ''}
        {f'<a class="btn" href="{pdf_v9_2}" target="_blank">PDF: Cap. 615 Bi-Weekly Digest</a>' if pdf_v9_2 else ''}
        {f'<a class="btn" href="{pdf_v9_3}" target="_blank">PDF: Data Verification Note (67/67)</a>' if pdf_v9_3 else ''}
      </div>
    </section>

    <section id="custody">
      <h2>5. Institutional Custody Discovery &amp; Brokerage Sales Enablement</h2>
      <p>12-account institutional pipeline workbook (PivotTables, VLOOKUP CRM handoff guards), competitive Hex Trust vs. OSL brokerage custody brief (1-second cold signing, US$25M cover, sub-account policy controls, bundled Chainalysis KYT/Travel Rule), and 30-min withdrawal reconciliation demo.</p>
      <div class="btn-row">
        {f'<a class="btn" href="{pdf_ht_brief}" target="_blank">PDF: Custody Discovery Brief</a>' if pdf_ht_brief else ''}
        {f'<a class="btn" href="{pdf_ht_demo}" target="_blank">PDF: Brokerage Demo Agenda</a>' if pdf_ht_demo else ''}
      </div>
    </section>
  </main>
</body>
</html>
"""
    (DOCS / "index.html").write_text(page_html, encoding="utf-8")
    print("Built GitHub Pages showcase at:", DOCS / "index.html")


if __name__ == "__main__":
    main()
