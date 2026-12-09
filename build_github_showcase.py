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

    mint_burn_table = _html_table(
        ["事件类型 (Event)", "evt_Transfer 判定规则", "对 totalSupply() 影响", "常见业务/边界说明"],
        [
            [
                "Mint（铸造）",
                "from == 0x0000000000000000000000000000000000000000 且 to != 0x0",
                "+value / 10^decimals（净增）",
                "发行商收到储备后增发；注意 rUSDY 等 Rebasing 代币通过份额乘数派息，不逐笔 emit Mint。",
            ],
            [
                "Burn（销毁）",
                "to == 0x0000000000000000000000000000000000000000 且 from != 0x0",
                "-value / 10^decimals（净减）",
                "合规赎回退出；注意转入 0x000...dEaD 或锁仓合约在链上属普通 Transfer，totalSupply() 不减。",
            ],
            [
                "Normal Transfer（普通转账）",
                "from != 0x0 且 to != 0x0",
                "0（总供应不变）",
                "冷热钱包归集、交易所充提与大额转账（>= $100k 计入资金流与持仓分布，不计入供应变化）。",
            ],
        ],
    )

    probe_supply = hkdap_probe.get("total_supply_tokens")
    probe_block = hkdap_probe.get("latest_block")
    probe_dec = hkdap_probe.get("erc20_decimals")
    probe_bytes = hkdap_probe.get("bytecode_bytes")
    probe_win = hkdap_probe.get("transfer_activity_in_window", {})
    probe_summary_text = (
        f"实测区块 #{probe_block:,} · totalSupply = {probe_supply:,.2f} HKDAP · {probe_dec} decimals · "
        f"{probe_bytes} B 字节码 · 近 2,000 区块 Mint:{probe_win.get('mint_events', 0)} / Burn:{probe_win.get('burn_events', 0)} / P2P:{probe_win.get('p2p_transfer_events', 0)}"
        if isinstance(probe_supply, (int, float)) and isinstance(probe_block, int)
        else "本地尚未生成 hkdap_live_probe.json"
    )

    reconcile_table = _html_table(
        ["对账层级", "校验方法 / 工具", "核心用途", "偏差原因与排查口径"],
        [
            [
                "Layer A：合约直读",
                "JSON-RPC 调用 totalSupply() 与 decimals()",
                "权威总供应量锚点",
                probe_summary_text,
            ],
            [
                "Layer B1：铸销累积",
                "DuneSQL 01：SUM(Mint) - SUM(Burn)",
                "追踪按日新增铸造与赎回流向",
                "SQL 截断自 2024-01-01 起算；早于 2024 年部署代币（OUSG/CFG/MPL）需叠加期初余额才可对平。",
            ],
            [
                "Layer B2：余额聚合",
                "DuneSQL 02：SUM(Received - Sent)",
                "核对四档持仓分层与 Top-10 集中度",
                "过滤 balance > 0.01 粉尘地址，因此聚合值会略低于 Layer A 合约 totalSupply()。",
            ],
            [
                "Layer C：TVL 交叉验证",
                "DefiLlama API vs. 链上供应量 × 价格",
                "协议整体量级与增长趋势交叉比对",
                f"当前看板 DefiLlama 总追踪 TVL = {tvl_str}；受多链部署、NAV 延迟与治理代币排除影响，仅作量级对照。",
            ],
        ],
    )

    unconfirmable_table = _html_table(
        ["无法确认的地址类别", "链上可观测状态", "为何无法单凭链上确认", "处理边界与规范"],
        [
            [
                "1. 无公开标签的普通 EOA",
                "仅可见公钥地址与转账金额",
                "03 SQL 依赖 labels.addresses；未上榜对手方归为 Unlabeled Peer，无法区分个人大户、OTC 或机构钱包。",
                "保留原始统计，不主观贴标签。",
            ],
            [
                "2. 未披露地址清单的 HK VATP",
                "仅见SFC持牌名录，缺少官方地址白皮书",
                "SFC 公示 13 家持牌 VATP 但多数未披露全部冷/热/归集地址，无法仅靠资金往来推断。",
                "只跟踪官方或可信公开标签已证实的实体。",
            ],
            [
                "3. 未声明用途的多签与托管金库",
                "可见 Safe / Proxy / Vault 合约码",
                "若无公告、审计报告或签名证明，无法区分发行商储备、客户隔离资产或做市库存。",
                "标为“合约托管待核验”，不归入单一用途。",
            ],
            [
                "4. 私有/联盟链内部账本（FRS02 等）",
                "公链上无对应区块浏览数据",
                "permissioned DLT 不对外公开内部节点与账户余额。",
                "在报告中显式区隔公链（FRS01）与私有链（FRS02）。",
            ],
            [
                "5. CEX 内部撮合与跨链桥中继",
                "链上仅见 Bridge/Router 中继或零交互",
                "交易所内部账本划转不上链；中继合约不能直接穿透识别最终受益人（UBO）。",
                "仅记录合约中继交互，不推断线下受益人。",
            ],
        ],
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
        <a href="#data-verification">6. Data Verification (数据核对)</a>
        <a href="#dd-agent">7. Due Diligence Agent</a>
        <a href="#vision-qc">8. Industrial Vision QC</a>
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

    <section id="data-verification">
      <h2>6. 数据核对与审计边界 (Data Verification &amp; Reconciliation)</h2>
      <p class="muted">本页系统说明看板在计算代币净供应、跨源对账及地址归因时的可验证边界，避免把普通归集误判为增发、把多链口径差异误判为账本错误，或对未公开地址做无依据猜测。</p>
      <h3>6.1 如何区分铸造 / 销毁（Mint / Burn）与普通转账</h3>
      {mint_burn_table}
      <h3>6.2 如何对账供应量（3-Layer Supply Reconciliation）</h3>
      {reconcile_table}
      <h3>6.3 哪些地址用途无法确认（Unconfirmable Address Roles）</h3>
      {unconfirmable_table}
    </section>

    <section id="dd-agent">
      <h2>7. Due Diligence Agent — Multi-Agent Company Research App</h2>
      <p>DeepAgents + LangChain + DeepSeek + Gradio app (May 2026): an orchestrator dispatches 5 parallel Phase-1 research subagents (corporate profile, financial health, litigation / regulatory, news / reputation, competitive landscape), fans out to 3 direct competitors, and synthesizes a cited, confidence-rated bilingual (ZH/EN) report with WeasyPrint PDF export. Tavily search with Parallel fallback, 240s timeout guardrails, background jobs with ~5s polling, and 100-run report history.</p>
      <div class="btn-row">
        <a class="btn" href="https://coderplayer66.github.io/due-diligence-agent/" target="_blank">Project Showcase</a>
        <a class="btn" href="https://github.com/Coderplayer66/due-diligence-agent" target="_blank">GitHub Source</a>
        <a class="btn" href="https://huggingface.co/spaces/KentXU8/Due_diligence_agent" target="_blank">Hugging Face Space</a>
      </div>
    </section>

    <section id="vision-qc">
      <h2>8. OpenCV Industrial Vision Inspection Prototype (<code>industrial-vision-qc</code>)</h2>
      <p>Smart Manufacturing machine vision QC pipeline (Python, OpenCV, NumPy, Pandas, PyYAML, Streamlit, 5 passing unit tests): contour-based part localization (<code>minAreaRect</code>), pixel-to-mm geometry measurement (<code>10.0 px/mm</code>), rule-based detection for black spots, scratches (<code>HoughLinesP</code>), and edge chips (convex hull deficit), achieving <strong>24/24 (12 PASS, 12 FAIL)</strong> on a 24-sample synthetic batch with documented subtype and calibration boundaries.</p>
      <div class="btn-row">
        <a class="btn" href="https://coderplayer66.github.io/industrial-vision-qc/" target="_blank">Project Showcase</a>
        <a class="btn" href="https://github.com/Coderplayer66/industrial-vision-qc" target="_blank">GitHub Source</a>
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
