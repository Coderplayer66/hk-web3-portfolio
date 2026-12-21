"""Standalone 10-section HTML page builders for F2, F3, F4, and the 3 Secondary Index projects.

Every page strictly implements the 10 mandatory sections:
  1. Problem
  2. Executive Summary (30-Second Conclusion)
  3. Data & Definitions (with primary sources, sample counts, and as-of dates)
  4. Methodology (with parameters and rejected alternatives)
  5. Pipeline Architecture (inline accessible SVG data-flow diagram)
  6. Results (charts prefaced by "What this tells you" + tabular data tables)
  7. Validation, Sensitivity & Test Coverage
  8. Limitations & Failure Conditions
  9. Reproduction (single-command local reproduction, versions, expected output)
  10. Source Code & Deliverables (dual links)
"""

from __future__ import annotations

import csv
import html
import json
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
ASSETS_DIR = DOCS / "assets"

GITHUB_USER = "https://github.com/Coderplayer66"
REPO_WEB3 = "https://github.com/Coderplayer66/hk-web3-portfolio"
REPO_VISION = "https://github.com/Coderplayer66/industrial-vision-qc"
SITE_VISION = "https://coderplayer66.github.io/industrial-vision-qc/"
REPO_DD = "https://github.com/Coderplayer66/due-diligence-agent"
SITE_DD = "https://coderplayer66.github.io/due-diligence-agent/"
HF_DD = "https://huggingface.co/spaces/KentXU8/Due_diligence_agent"
REPO_PERP = "https://github.com/Coderplayer66/perp-alpha"
SITE_PERP = "https://coderplayer66.github.io/perp-alpha/"
REPO_QG = "https://github.com/Coderplayer66/QuantGuard"
SITE_QG = "https://coderplayer66.github.io/QuantGuard/"
LINKEDIN_URL = "https://www.linkedin.com/in/zhikang-xu"
EMAIL = "zhikangxu66@gmail.com"
SITE_URL = "https://coderplayer66.github.io/hk-web3-portfolio/"

PACK_URL_PATH = "hk-regulatory-research/03_%E5%85%AC%E5%BC%80%E6%9D%A5%E6%BA%90%E9%92%B1%E5%8C%85%E6%A0%87%E7%AD%BE%E4%B8%8E%E8%AF%81%E6%8D%AE%E5%8C%85"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def render_project_nav(active_slug: str, code_url: str) -> str:
    items = [
        ("funding-basis.html", "F1 Funding &amp; Basis"),
        ("hk-rwa-onchain.html", "F2 HK RWA"),
        ("ofac-compliance.html", "F3 OFAC Screening"),
        ("industrial-vision-qc.html", "F4 Vision QC"),
    ]
    links = ['<a class="nav-link" href="../index.html">Portfolio</a>']
    for slug, label in items:
        cls = "nav-link active" if slug == active_slug else "nav-link"
        links.append(f'<a class="{cls}" href="{slug}">{label}</a>')
    links.append('<a class="nav-link" href="../index.html#index">Index</a>')
    links.append(f'<a class="nav-link" href="{code_url}" target="_blank" rel="noopener">View Code</a>')
    return f"""  <nav class="topbar" aria-label="Primary navigation">
    <div class="topbar-inner">
      <a class="brand" href="../index.html">Zhikang Xu</a>
      <div class="nav-links">
        {''.join(links)}
      </div>
    </div>
  </nav>"""


def render_svg_flow(aria_label: str, stages: list[tuple[str, str, str, str]]) -> str:
    """Render a uniform 5-stage inline SVG data-flow architecture diagram."""
    xs = [18, 180, 342, 504, 666]
    w = 136
    boxes = []
    for idx, (step_tag, title, sub1, sub2) in enumerate(stages):
        x = xs[idx]
        cx = x + w // 2
        stroke = "#0369a1" if idx == 2 else "#94a3b8"
        sw = "1.4" if idx == 2 else "1"
        boxes.append(
            f'  <rect x="{x}" y="24" width="{w}" height="88" rx="6" fill="#ffffff" stroke="{stroke}" stroke-width="{sw}"/>\n'
            f'  <text x="{cx}" y="47" text-anchor="middle" fill="#0369a1" font-size="9.5" font-weight="700">{html.escape(step_tag)}</text>\n'
            f'  <text x="{cx}" y="66" text-anchor="middle" fill="#0f172a" font-size="10.5" font-weight="700">{html.escape(title)}</text>\n'
            f'  <text x="{cx}" y="83" text-anchor="middle" fill="#334155" font-size="9">{html.escape(sub1)}</text>\n'
            f'  <text x="{cx}" y="98" text-anchor="middle" fill="#475569" font-size="8.5">{html.escape(sub2)}</text>'
        )
    arrows = []
    for idx in range(4):
        x1 = xs[idx] + w
        x2 = xs[idx + 1] - 2
        arrows.append(f'  <line x1="{x1}" y1="68" x2="{x2}" y2="68" stroke="#0369a1" stroke-width="1.5" marker-end="url(#arrow)"/>')

    return f"""<svg viewBox="0 0 820 136" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{html.escape(aria_label)}">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0369a1"/>
    </marker>
  </defs>
  <rect x="1" y="1" width="818" height="134" rx="8" fill="#f8fafc" stroke="#cbd5e1"/>
{chr(10).join(boxes)}
{chr(10).join(arrows)}
</svg>"""


def render_toc_items() -> str:
    toc = [
        ("problem", "1. Problem"),
        ("summary", "2. Executive Summary"),
        ("data", "3. Data & Definitions"),
        ("methodology", "4. Methodology"),
        ("architecture", "5. Architecture"),
        ("results", "6. Results"),
        ("validation", "7. Validation & Tests"),
        ("limitations", "8. Limitations"),
        ("reproduce", "9. Reproduction"),
        ("links", "10. Code & Links"),
    ]
    return "\n".join(f'          <a class="toc-link" href="#{sid}">{html.escape(lbl)}</a>' for sid, lbl in toc)


PROJECT_ENHANCE_JS = """  <dialog id="img-lightbox" class="lightbox" aria-label="Enlarged chart preview">
    <div class="lightbox-inner">
      <button type="button" class="lightbox-close" id="lb-close" aria-label="Close enlarged chart">Close (Esc)</button>
      <img id="lb-img" src="" alt="" />
      <p id="lb-cap" class="lightbox-cap"></p>
    </div>
  </dialog>
  <script>
  (function () {
    const dlg = document.getElementById('img-lightbox');
    const lbImg = document.getElementById('lb-img');
    const lbCap = document.getElementById('lb-cap');
    const lbClose = document.getElementById('lb-close');
    if (dlg && lbImg) {
      document.querySelectorAll('figure img').forEach(img => {
        img.setAttribute('tabindex', '0');
        img.setAttribute('role', 'button');
        const open = () => {
          lbImg.src = img.src;
          lbImg.alt = img.alt;
          const fig = img.closest('figure');
          const cap = fig ? fig.querySelector('figcaption') : null;
          lbCap.textContent = cap ? cap.textContent : img.alt;
          dlg.showModal();
        };
        img.addEventListener('click', open);
        img.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
      });
      lbClose.addEventListener('click', () => dlg.close());
      dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
    }
    const sections = Array.from(document.querySelectorAll('main section[id]'));
    const tocLinks = Array.from(document.querySelectorAll('.toc-desktop .toc-link'));
    if (sections.length && tocLinks.length && 'IntersectionObserver' in window) {
      const obs = new IntersectionObserver(entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            const id = entry.target.id;
            tocLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + id));
          }
        });
      }, { rootMargin: '-18% 0px -68% 0px' });
      sections.forEach(s => obs.observe(s));
      tocLinks[0].classList.add('active');
    }
  })();
  </script>"""


def render_page_shell(
    slug: str,
    title_tag: str,
    meta_desc: str,
    eyebrow: str,
    h1: str,
    lead: str,
    hero_buttons_html: str,
    kpi_cards_html: str,
    sections_html: str,
    code_url: str,
) -> str:
    toc_links = render_toc_items()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title_tag)} | Zhikang Xu</title>
  <meta name="description" content="{html.escape(meta_desc)}" />
  <meta property="og:title" content="{html.escape(title_tag)} — Zhikang Xu" />
  <meta property="og:description" content="{html.escape(meta_desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{SITE_URL}projects/{slug}" />
  <meta property="og:image" content="{SITE_URL}assets/og-card.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="icon" type="image/svg+xml" href="../assets/favicon.svg" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
{render_project_nav(slug, code_url)}
  <div class="wrap">
    <header class="hero">
      <div class="eyebrow">{html.escape(eyebrow)}</div>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
      <div class="hero-links">
        {hero_buttons_html}
      </div>
      <div class="kpi-strip">
        {kpi_cards_html}
      </div>
    </header>
    <div class="proj-layout">
      <aside class="toc-desktop" aria-label="Section navigation">
        <div class="toc-title">On this page</div>
        <nav class="toc-list">
{toc_links}
        </nav>
      </aside>
      <main>
        <details class="toc-mobile">
          <summary>Jump to Section (10)</summary>
          <nav class="toc-list">
{toc_links}
          </nav>
        </details>
{sections_html}
      </main>
    </div>
    <footer>
      Zhikang Xu · <a href="../index.html">Portfolio</a> · <a href="{GITHUB_USER}" target="_blank" rel="noopener">GitHub</a> · <a href="{LINKEDIN_URL}" target="_blank" rel="noopener">LinkedIn</a> · <a href="mailto:{EMAIL}">{EMAIL}</a>
    </footer>
  </div>
{PROJECT_ENHANCE_JS}
</body>
</html>
"""


def render_regulatory_chart() -> Path:
    """Render 3-color colorblind-safe HK VATP & Stablecoin Licensing chart."""
    reg_dir = ASSETS_DIR / "reg"
    reg_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.8,
        }
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.1), dpi=180)
    fig.patch.set_facecolor("#ffffff")

    years = ["2020", "2022", "2024", "2025", "2026"]
    counts = [1, 1, 5, 4, 2]
    ax1.set_facecolor("#ffffff")
    bars1 = ax1.bar(years, counts, width=0.52, color="#0f172a", alpha=0.92)
    for b, v in zip(bars1, counts):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.15, str(v), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0f172a")
    ax1.set_ylim(0, 6.2)
    ax1.set_ylabel("Formally Licensed VATP Operators", fontsize=9.5, color="#334155")
    ax1.set_title("A. SFC Formal VATP Licences by Year (Total = 13)", fontsize=11, fontweight="bold", color="#0f172a", loc="left")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", color="#e2e8f0", alpha=0.8)

    cats = [
        "HKMA FRS Stablecoin\nLicensees (of 36 apps)",
        "SFC VATP Closing-Down\nList (Matrixport HK)",
        "SFC VATP Applicants\n(Not Formally Licensed)",
        "SFC Formally Licensed\nVATPs (as of 16 Oct 2026)",
    ]
    vals = [2, 1, 5, 13]
    cols = ["#0284c7", "#d97706", "#d97706", "#0f172a"]
    ax2.set_facecolor("#ffffff")
    bars2 = ax2.barh(cats, vals, height=0.55, color=cols, alpha=0.92)
    for b, v in zip(bars2, vals):
        ax2.text(v + 0.3, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=9.5, fontweight="bold", color="#0f172a")
    ax2.set_xlim(0, 15.5)
    ax2.set_xlabel("Official Register Entity Count (Verified 2026-12-02)", fontsize=9.5, color="#334155")
    ax2.set_title("B. Hong Kong Statutory Register Perimeter", fontsize=11, fontweight="bold", color="#0f172a", loc="left")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle="--", color="#e2e8f0", alpha=0.8)

    fig.tight_layout()
    out = reg_dir / "fig1_hk_licensing_perimeter.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ============================================================================
# F2: Hong Kong RWA & On-Chain Supply Reconciliation Tracker
# ============================================================================
def build_f2_page() -> str:
    rwa_dir = ROOT / "rwa-tokenomics" / "01_hk_rwa_dune_tracker"
    kpis = json.loads((rwa_dir / "data" / "rwa_kpis.json").read_text(encoding="utf-8"))
    proto_rows = _read_csv(rwa_dir / "data" / "rwa_protocol_summary.csv")
    rpc_payload = json.loads((rwa_dir / "data" / "onchain_erc20_supply.json").read_text(encoding="utf-8"))
    rpc_rows = rpc_payload["contracts"]

    as_of_tvl = kpis["generated_at_utc"][:10]
    as_of_rpc = rpc_payload["probed_at_utc"][:10]
    tvl_b = kpis["total_tracked_tvl_usd"] / 1e9
    hkdap_row = next(r for r in rpc_rows if r["erc20_symbol"] == "HKDAP")
    hkdap_m = hkdap_row["total_supply_tokens"] / 1e6

    proto_trs = []
    for r in proto_rows:
        c30 = float(r["change_30d_pct"])
        c90 = float(r["change_90d_pct"])
        c1y = float(r["change_period_pct"])
        cls30 = "pos" if c30 > 0 else ("neg" if c30 < 0 else "")
        cls90 = "pos" if c90 > 0 else ("neg" if c90 < 0 else "")
        cls1y = "pos" if c1y > 0 else ("neg" if c1y < 0 else "")
        proto_trs.append(
            f"<tr><td><strong>{html.escape(r['protocol'])}</strong></td>"
            f"<td>{html.escape(r['vertical'])}</td>"
            f"<td class='num'>${float(r['latest_tvl_usd'])/1e6:,.2f}M</td>"
            f"<td class='num'>{float(r['market_share_pct']):.2f}%</td>"
            f"<td class='num {cls30}'>{c30:+.2f}%</td>"
            f"<td class='num {cls90}'>{c90:+.2f}%</td>"
            f"<td class='num {cls1y}'>{c1y:+.2f}%</td></tr>"
        )

    rpc_trs = []
    for r in rpc_rows:
        addr_short = r["contract_address"][:8] + "..." + r["contract_address"][-6:]
        rpc_trs.append(
            f"<tr><td><strong>{html.escape(r['erc20_symbol'])}</strong> ({html.escape(r['erc20_name'])})</td>"
            f"<td>{html.escape(r['category'])}</td>"
            f"<td><code>{addr_short}</code></td>"
            f"<td class='num'>{r['decimals']}</td>"
            f"<td class='num'><strong>{float(r['total_supply_tokens']):,.2f}</strong></td>"
            f"<td class='num'>{r['bytecode_bytes']:,} B</td>"
            f"<td class='num'>#{r['latest_block']:,}</td></tr>"
        )

    code_url = f"{REPO_WEB3}/tree/main/rwa-tokenomics/01_hk_rwa_dune_tracker"
    data_url = f"{REPO_WEB3}/tree/main/rwa-tokenomics/01_hk_rwa_dune_tracker/data"
    sql_url = f"{REPO_WEB3}/tree/main/rwa-tokenomics/01_hk_rwa_dune_tracker/sql"

    hero_btns = (
        f'<a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View Source &amp; SQL</a>'
        f'<a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Inspect TVL &amp; RPC CSVs</a>'
        '<a class="btn btn-secondary" href="../index.html">Back to Portfolio</a>'
    )
    kpis_html = f"""
        <a class="kpi-card" href="#results">
          <div class="kpi-val">${tvl_b:.2f}B</div>
          <div class="kpi-lbl">Tracked RWA Protocol TVL</div>
          <div class="kpi-meta">6 protocols · DefiLlama ({as_of_tvl})</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">4,407 HHI</div>
          <div class="kpi-lbl">Protocol Concentration</div>
          <div class="kpi-meta">Top-1 Maple 63.54% · Top-2 76.66%</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{hkdap_m:.2f}M HKDAP</div>
          <div class="kpi-lbl">Live Ethereum RPC Supply</div>
          <div class="kpi-meta">HKMA FRS01 · Block #{hkdap_row['latest_block']:,}</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">6 Contracts / 6 Tests</div>
          <div class="kpi-lbl">Mainnet RPC &amp; Unit Tests</div>
          <div class="kpi-meta">4 Trino DuneSQL templates ({as_of_rpc})</div>
        </a>"""

    svg_html = render_svg_flow(
        "F2 RWA On-Chain Tracker Architecture",
        [
            ("1. INGESTION", "DefiLlama + ETH RPC", "Exact-slug TVL API", "Keyless eth_call / logs"),
            ("2. STORAGE & SCHEMA", "CSV / JSON + SQL", "rwa_tvl_timeseries.csv", "onchain_erc20_supply.csv"),
            ("3. RECONCILIATION", "3-Layer Supply Audit", "0x0 Mint/Burn vs dEaD", "HHI & ticket tiers"),
            ("4. VALIDATION", "Bytecode & Unit Tests", "6/6 tests passing", "Caught 0-byte OUSG typo"),
            ("5. PRESENTATION", "Static Report + SQL", "3-color PNG charts", "4 DuneSQL queries"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Research &amp; engineering question:</strong> How can analysts measure concentration across tokenized private credit and US Treasury protocols while reconciling on-chain ERC-20 circulating supply (including Hong Kong's first HKMA-licensed stablecoin) without miscounting rebasing tokens, wallet sweeps, or dead-address transfers?</p>
        <p><strong>Why it matters:</strong> RWA dashboards routinely conflate off-chain attested AUM, multi-chain TVL, and raw ERC-20 transfer volume. For risk and compliance teams in Hong Kong, distinguishing public Ethereum token state (such as Anchorpoint's <code>FRS01</code> <code>HKDAP</code>) from closed-loop bank DLT rails (such as HSBC's <code>FRS02</code> RedCoin) requires explicit three-layer reconciliation rules.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>High credit concentration ($2.84B tracked TVL as of {as_of_tvl}):</strong> Across 6 representative RWA protocols fetched via exact-slug DefiLlama ETL, Private &amp; PayFi Credit (Maple Finance + Huma Finance) accounts for <strong>$2,173.44M (76.66%)</strong>, Tokenized Treasuries (Ethena USDtb, Frax USD, Sky RWA) account for <strong>$506.64M (17.87%)</strong>, and Tokenized Real Estate (RealT) accounts for <strong>$155.07M (5.47%)</strong>. Protocol-level Herfindahl-Hirschman Index stands at <strong>4,407</strong> (highly concentrated), led by Maple Finance at 63.54%.</li>
          <li><strong>Live Ethereum Mainnet ERC-20 verification ({as_of_rpc}):</strong> Direct JSON-RPC calls (<code>eth_getCode</code>, <code>totalSupply()</code>, <code>decimals()</code>) at Block <code>#{hkdap_row['latest_block']:,}</code> verified 6 contracts: Anchorpoint <code>HKDAP</code> (HKMA licence <code>FRS01</code>) holds <strong>{hkdap_row['total_supply_tokens']:,.2f} HKDAP</strong> (~US$12.2M at 7.80 HKD/USD, up +40.25% from 68.10M on 2026-12-04), alongside Ondo <code>USDY</code> (<strong>1,087.15M</strong>), Ondo <code>OUSG</code> (<strong>1.10M</strong> shares), Ondo <code>rUSDY</code> (<strong>5.65M</strong>), Centrifuge <code>CFG</code> (<strong>705.91M</strong>), and Maple <code>MPL</code> (<strong>10.00M</strong>).</li>
          <li><strong>Audit finding from live bytecode probing:</strong> Running live <code>eth_getCode</code> checks exposed a legacy typo in earlier SQL templates where an outdated <code>OUSG</code> address returned <code>0 bytes</code> of deployed code — validating why contract-level bytecode checks must precede SQL deployment.</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Source 1 — Protocol TVL series:</strong> DefiLlama REST API (<code>https://api.llama.fi/protocol/{{slug}}</code>), trailing 365 daily UTC observations through <strong>{as_of_tvl}</strong> across 6 exact slugs (<code>maple</code>, <code>huma</code>, <code>ethena-usdtb</code>, <code>realt-tokens</code>, <code>frax-usd</code>, <code>sky-rwa</code>; 2,190 protocol-days). When root <code>tvl</code> is empty, <code>_extract_tvl_rows()</code> sums chain-level TVL while excluding double-counted <code>borrowed</code>, <code>staking</code>, and <code>pool2</code> keys.</li>
          <li><strong>Source 2 — Ethereum Mainnet RPC state:</strong> Keyless JSON-RPC calls via <code>ethereum-rpc.publicnode.com</code> (with automatic failover to <code>eth.drpc.org</code> and <code>1rpc.io</code>) executed on <strong>{as_of_rpc}</strong> at Block <code>#{hkdap_row['latest_block']:,}</code>.</li>
          <li><strong>Key metric definitions:</strong>
            <ul>
              <li><code>HHI</code>: Sum of squared protocol market-share percentages <code>&Sigma;(s_i &times; 100)^2</code> on a 0–10,000 scale (&gt;2,500 indicates high concentration).</li>
              <li><code>ERC-20 Circulating Supply</code>: Raw integer <code>totalSupply() / 10^decimals</code> read directly from contract storage, cross-checked against net zero-address <code>evt_Transfer</code> mints minus burns.</li>
            </ul>
          </li>
          <li><strong>Scope differences vs. external aggregators (RWA.xyz / Etherscan):</strong> (1) Private-ledger issuances such as HSBC RedCoin (<code>FRS02</code>, distributed via PayMe and HSBC HK App without a public EVM contract) have zero public RPC footprint and are documented separately rather than interpolated; (2) governance/security tokens (<code>CFG</code>, <code>MPL</code>) reflect token supply rather than underlying loan-book AUM, which is why loan-book TVL is sourced from DefiLlama protocol adapters.</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology &amp; 3-Layer Supply Reconciliation</h2>
        <ul>
          <li><strong>Exact-slug ETL + deterministic RPC ABI decoding:</strong> Avoids third-party paid indexers by pairing DefiLlama's free protocol endpoint with pure-Python 4-byte selector decoding (<code>0x06fdde03</code> name, <code>0x95d89b41</code> symbol, <code>0x313ce567</code> decimals, <code>0x18160ddd</code> totalSupply) and progressive block-window fallback for <code>eth_getLogs</code>.</li>
          <li><strong>Four parameterized Trino / DuneSQL queries (<a href="{sql_url}" target="_blank" rel="noopener"><code>sql/01..04.sql</code></a>):</strong> Cover (1) daily zero-address mint/burn net supply &amp; USD valuation via dynamic <code>tokens.erc20</code> decimal joins, (2) holder-tier distribution &amp; Top-10 share, (3) HKD stablecoin transfer velocity &amp; &ge;$100k institutional flow filtering, and (4) permissioned (<code>OUSG</code>) vs. transferable (<code>USDY</code>) median ticket-size comparison.</li>
          <li><strong>Rejected alternatives:</strong> Rejected fuzzy DefiLlama name search after early prototypes matched unrelated fork slugs; rejected paid Dune API execution for CI builds so every data check runs zero-cost and keyless; rejected treating <code>0x000...dEaD</code> transfers as supply burns because ERC-20 <code>totalSupply()</code> remains unchanged.</li>
        </ul>

        <h3>Three-Layer Supply &amp; Attribution Audit Rules</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Event / Check Layer</th><th>On-Chain Rule (<code>evt_Transfer</code> / RPC)</th><th>Effect on <code>totalSupply()</code></th><th>Audit &amp; Edge-Case Boundary</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>Mint (Issuance)</strong></td><td><code>from == 0x000...0000</code> and <code>to != 0x0</code></td><td class="pos"><code>+value / 10^decimals</code></td><td>Triggered upon fiat/reserve subscription; note rebasing wrappers (<code>rUSDY</code>) accrue yield via share multipliers without emitting per-holder Mint logs.</td></tr>
              <tr><td><strong>Burn (Redemption)</strong></td><td><code>to == 0x000...0000</code> and <code>from != 0x0</code></td><td class="neg"><code>-value / 10^decimals</code></td><td>Statutory redemption burn; transfers to <code>0x000...dEaD</code> or lock contracts are normal transfers and do <strong>not</strong> reduce <code>totalSupply()</code>.</td></tr>
              <tr><td><strong>Normal Transfer</strong></td><td><code>from != 0x0</code> and <code>to != 0x0</code></td><td><code>0</code> (supply invariant)</td><td>Custody cold-to-hot sweeps and secondary settlement; transfers &ge;$100k enter institutional flow velocity metrics, never net issuance.</td></tr>
              <tr><td><strong>Unattributed EOA</strong></td><td>No primary issuer FAQ or regulator filing</td><td>Held in circulating float</td><td>Labeled <code>Unverified EOA / Unknown Purpose</code>; heuristic cluster guesses are excluded from compliance-grade reporting.</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results</h2>

        <h3>6.1 RWA TVL Trajectory by Asset Vertical</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Institutional &amp; PayFi credit dominates the tracked $2.84B RWA sample (76.7%), peaking above $3.4B in Q3 2026 before moderating in Q4, while Huma Finance grew +121.99% YoY against contractions in Ethena USDtb (-58.84% YoY) and Maple (-35.65% YoY).</div>
        <figure>
          <img src="../assets/rwa/fig1_rwa_tvl_by_vertical.png" alt="Stacked area chart of tracked RWA TVL across Private and PayFi Credit, Tokenized Treasuries, and Tokenized Real Estate through 2026-12-14" loading="lazy" />
          <figcaption>Source: DefiLlama protocol API exact-slug ETL (trailing 365 days as of {as_of_tvl}). Palette limited to 3 colorblind-safe series.</figcaption>
        </figure>

        <h3>6.2 Protocol Concentration &amp; Market Share Snapshot</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Protocol market share is heavily top-heavy (HHI = 4,407): Maple Finance ($1,801.4M, 63.5%) and Huma Finance ($372.0M, 13.1%) capture 76.7% of tracked TVL, whereas individual tokenized Treasury wrappers remain fragmented across USDtb (12.4%), Frax USD (3.0%), and Sky RWA (2.5%).</div>
        <figure>
          <img src="../assets/rwa/fig2_rwa_protocol_concentration.png" alt="Horizontal bar chart of RWA protocol TVL and market share showing HHI 4407 and Top-2 share 76.7 percent as of 2026-12-14" loading="lazy" />
          <figcaption>Source: fetch_rwa_metrics.py output table rwa_protocol_summary.csv (as of {as_of_tvl}).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Protocol</th><th>Vertical</th><th class="num">Latest TVL (USD)</th><th class="num">Share</th><th class="num">30d Change</th><th class="num">90d Change</th><th class="num">365d Change</th></tr>
            </thead>
            <tbody>{''.join(proto_trs)}</tbody>
          </table>
        </div>

        <h3>6.3 Live Ethereum Mainnet ERC-20 Contract Probe ({as_of_rpc})</h3>
        <div class="takeaway"><strong>What this tells you:</strong> All 6 SQL-tracked RWA and HKMA stablecoin contracts resolve live bytecode on Ethereum Mainnet; Anchorpoint's HKMA-licensed HKDAP (6 decimals, 1,945-byte proxy bytecode) reached 95.52M HKDAP total supply at Block #{hkdap_row['latest_block']:,}.</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Token (ERC-20 Name)</th><th>Category</th><th>Contract</th><th class="num">Dec</th><th class="num">Live <code>totalSupply()</code></th><th class="num">Bytecode</th><th class="num">Block</th></tr>
            </thead>
            <tbody>{''.join(rpc_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Sensitivity &amp; Test Coverage</h2>
        <ul>
          <li><strong>Automated unit test suite (<code>tests/test_rwa_tracker.py</code> — 6/6 passing in 0.05s):</strong>
            <ul>
              <li><code>test_transfer_mint_burn_and_dead_sink_reconciliation</code>: Confirms zero-address mints (<code>+500</code>) and burns (<code>-125</code>) update supply while transfers to <code>0x000...dEaD</code> report <code>total_supply_delta = 0.0</code>.</li>
              <li><code>test_abi_decoders_and_sql_contract_alignment</code>: Verifies raw EVM hex decoding for <code>uint256</code> and dynamic ABI strings (<code>"HKDAP"</code>) across all 6 contracts.</li>
              <li><code>test_hhi_and_top_share</code> &amp; <code>test_ticket_size_bucketing</code>: Validates HHI bounds (4 equal holders &rarr; <code>HHI = 2,500</code>) and tier classification.</li>
              <li><code>test_sql_files_present_and_nonempty</code>: Asserts all 4 Trino SQL scripts join <code>tokens.erc20</code> dynamically rather than hardcoding 18 decimals (which would understate 6-decimal <code>HKDAP</code> by <code>10^12</code>).</li>
            </ul>
          </li>
          <li><strong>Cross-temporal RPC check on <code>HKDAP</code>:</strong> Confirmed supply expansion from <code>68,104,053.91 HKDAP</code> (Block <code>#26,554,484</code> on 2026-12-04) to <code>{hkdap_row['total_supply_tokens']:,.2f} HKDAP</code> (Block <code>#{hkdap_row['latest_block']:,}</code> on {as_of_rpc}) with identical <code>1,945</code>-byte contract code and <code>6</code> decimals.</li>
          <li><strong>Companion GBA receivable unit-economics sensitivity (Case Study in <code>rwa-tokenomics/02_hk_rwa_research_report</code>):</strong> Modeled an illustrative $50M short-duration trade-receivable tokenization vehicle to test fee drag — showing net investor yield clears T-bill hurdles only when annual servicing + legal/SPV overhead stays below ~145 bps.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Private bank DLT blind spot:</strong> Public Ethereum RPC and DefiLlama adapters cannot observe closed-loop bank ledgers (e.g., HSBC RedCoin <code>FRS02</code> or bilateral tokenized deposits under HKMA Project Ensemble).</li>
          <li><strong>Public RPC log-window throttling:</strong> Free public JSON-RPC endpoints cap <code>eth_getLogs</code> range scans to ~1,000–2,000 blocks. Full genesis-to-head holder balance reconstruction requires running the included DuneSQL queries on an indexed warehouse.</li>
          <li><strong>Multi-chain supply split:</strong> Tokens such as <code>USDY</code> also circulate on Solana, Arbitrum, and Mantle; Ethereum Mainnet <code>totalSupply()</code> measures the L1 contract tranche rather than omnichain issuer AUM.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12 with <code>pandas&gt;=2.2</code>, <code>numpy&gt;=1.26</code>, <code>matplotlib&gt;=3.9</code>, and <code>requests&gt;=2.32</code>. Uses keyless public endpoints (plus offline <code>--render-cached</code> / <code>--demo</code> modes).</p>
<pre><code>cd rwa-tokenomics/01_hk_rwa_dune_tracker
python3 scripts/fetch_rwa_metrics.py --render-cached   # or omit --render-cached to pull fresh DefiLlama TVL
python3 scripts/probe_rwa_contracts.py                 # probes live Ethereum Mainnet bytecode &amp; totalSupply()
python3 tests/test_rwa_tracker.py                      # runs 6/6 reconciliation, ABI &amp; SQL tests</code></pre>
        <p>Expected output: JSON KPI summary (<code>total_tracked_tvl_usd: 2835147823.0</code>), 6-contract Ethereum Mainnet table in <code>data/onchain_erc20_supply.csv</code>, 2 PNG charts in <code>charts/</code>, and <code>Ran 6 tests ... OK</code>.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Code &amp; Deliverables</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View Python &amp; SQL Repository</a>
          <a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Download TVL &amp; RPC CSVs</a>
          <a class="btn btn-secondary" href="../index.html">Return to Portfolio</a>
        </div>
        <p class="section-note">Includes a local Streamlit explorer (<code>streamlit run app.py</code>); hosted as static HTML + committed CSV/JSON outputs so data snapshots remain permanently auditable without server cold-starts.</p>
      </section>
"""
    return render_page_shell(
        slug="hk-rwa-onchain.html",
        title_tag="F2: Hong Kong RWA & On-Chain Supply Reconciliation Tracker",
        meta_desc="Exact-slug DefiLlama RWA TVL pipeline ($2.84B across 6 protocols), live Ethereum Mainnet JSON-RPC contract probe (Anchorpoint HKDAP FRS01 95.52M supply), Trino DuneSQL suite, and 3-layer supply reconciliation.",
        eyebrow="Flagship F2 · On-Chain & RWA Data · Personal Project",
        h1="Hong Kong RWA &amp; On-Chain Supply Reconciliation Tracker",
        lead="Reconciling $2.84B in protocol TVL with live Ethereum Mainnet ERC-20 state across tokenized credit, US Treasury wrappers, and Hong Kong's HKMA-licensed FRS01 stablecoin (HKDAP).",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=code_url,
    )


# ============================================================================
# F3: OFAC SDN Sanctions Screening & Multi-Chain Compliance Audit
# ============================================================================
def build_f3_page() -> str:
    pack_dir = ROOT / "hk-regulatory-research" / "03_公开来源钱包标签与证据包"
    summ = json.loads((pack_dir / "outputs" / "screening_summary.json").read_text(encoding="utf-8"))
    trunc_rows = _read_csv(pack_dir / "outputs" / "ofac_truncation_audit.csv")
    pipe_rows = _read_csv(pack_dir / "outputs" / "address_pipeline_comparison.csv")
    sweep_rows = _read_csv(pack_dir / "outputs" / "name_screening_sensitivity.csv")

    trunc_trs = []
    for r in trunc_rows:
        fn_v = float(r["csv_truncation_fn_rate_pct"])
        cls = "neg" if fn_v > 0 else "pos"
        trunc_trs.append(
            f"<tr><td><strong>{html.escape(r['entity_name'])}</strong></td>"
            f"<td class='num'>{r['sdn_uid']}</td>"
            f"<td>{html.escape(r['programs'])}</td>"
            f"<td class='num'>{r['xml_field_count']}</td>"
            f"<td class='num'>{r['xml_unique_addresses']}</td>"
            f"<td class='num'>{int(r['full_remarks_char_len']):,} chars</td>"
            f"<td class='num'>{r['sdn_csv_retained_unique']}</td>"
            f"<td class='num {cls}'><strong>{r['sdn_csv_dropped_unique']} ({fn_v:.1f}%)</strong></td></tr>"
        )

    pipe_trs = []
    for r in pipe_rows:
        rec = float(r["recall_pct"])
        cls = "pos" if rec == 100.0 else "neg"
        pipe_trs.append(
            f"<tr><td><strong>{html.escape(r['pipeline'])}</strong></td>"
            f"<td class='num'>{r['tp']} / {r['sanctioned_queries']}</td>"
            f"<td class='num'>{r['fn']}</td>"
            f"<td class='num'>{r['fp']}</td>"
            f"<td class='num'>{r['invalid_checksum_rejected']} / 10</td>"
            f"<td class='num {cls}'><strong>{rec:.2f}%</strong></td>"
            f"<td class='num'>{float(r['precision_pct']):.2f}%</td></tr>"
        )

    sweep_trs = []
    for r in sweep_rows:
        sweep_trs.append(
            f"<tr><td><strong>{html.escape(r['configuration'])}</strong></td>"
            f"<td class='num'>{r['threshold']}</td>"
            f"<td class='num'>{r['tp']} / 16</td>"
            f"<td class='num'>{r['fn']}</td>"
            f"<td class='num'>{r['fp']} / 24</td>"
            f"<td class='num'>{float(r['recall_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['precision_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['f1_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['false_positive_rate_pct']):.2f}%</td></tr>"
        )

    code_url = f"{REPO_WEB3}/tree/main/{PACK_URL_PATH}"
    tools_url = f"{REPO_WEB3}/tree/main/{PACK_URL_PATH}/tools"

    hero_btns = (
        f'<a class="btn btn-primary" href="{tools_url}" target="_blank" rel="noopener">View Screening Engine Code</a>'
        f'<a class="btn btn-secondary" href="{code_url}" target="_blank" rel="noopener">Inspect Evidence Pack</a>'
        '<a class="btn btn-secondary" href="hk-regulatory-register.html">HK VATP Register Page</a>'
    )
    kpis_html = f"""
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{summ['overall_csv_truncation_fn_rate_pct']:.1f}% FN</div>
          <div class="kpi-lbl">OFAC sdn.csv Truncation Loss</div>
          <div class="kpi-meta">{summ['total_csv_dropped_unique']}/{summ['total_xml_unique_addresses']} unique addrs dropped</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">100% / 0 FP</div>
          <div class="kpi-lbl">XML + Canonical Recall</div>
          <div class="kpi-meta">100-query multi-chain benchmark</div>
        </a>
        <a class="kpi-card" href="#data">
          <div class="kpi-val">67 / 67</div>
          <div class="kpi-lbl">Cryptographic Checksums</div>
          <div class="kpi-meta">ETH EIP-55 · BTC/TRX Base58Check</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">7 / 7 Tests</div>
          <div class="kpi-lbl">Zero-Dependency Validation</div>
          <div class="kpi-meta">OFAC snapshot 2026-12-02</div>
        </a>"""

    svg_html = render_svg_flow(
        "F3 OFAC Sanctions Screening Architecture",
        [
            ("1. INGESTION", "OFAC XML vs CSV", "19,630 SDN records", "Publish 12/02/2026"),
            ("2. CANONICALIZATION", "Keccak & Base58Check", "EIP-55 lowercase key", "0x00 / 0x05 / 0x41 byte"),
            ("3. MATCHING ENGINE", "Address + Name Fuzzy", "100-query address suite", "40-entity token blend"),
            ("4. VALIDATION", "Truncation & FP/FN", "5 thresholds swept", "7/7 unit tests passing"),
            ("5. AUDIT OUTPUT", "Evidence & CSVs", "Confidence grading", "Static compliance report"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Compliance engineering question:</strong> How many sanctioned cryptocurrency addresses are silently missed when a screening pipeline ingests OFAC's human-readable <code>sdn.csv</code> instead of structured <code>sdn.xml</code>, and how do address canonicalization and fuzzy entity-name thresholds trade off false negatives against compliance review overload?</p>
        <p><strong>Why it matters:</strong> Under Hong Kong's Cap. 615 AML/CTF guidelines and Cap. 656 stablecoin rules, licensed VATPs and stablecoin issuers must screen wallet addresses and Travel Rule counterparty names before settlement. An ingestion truncation bug or case-sensitive hex mismatch creates silent sanctions exposure before any risk score is even computed.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>56.92% silent false-negative rate from <code>sdn.csv</code> remarks truncation (as of 2026-12-02):</strong> Across 3 major crypto-designated SDN entities (<code>LAZARUS GROUP</code> UID 27307, <code>GARANTEX EUROPE OU</code> UID 36025, <code>BLENDER.IO</code> UID 37070), official <code>sdn.xml</code> lists <strong>66 address fields (65 unique addresses)</strong>, whereas <code>sdn.csv</code> truncates its remarks column at 1,000 characters — retaining only <strong>28 unique addresses</strong> and silently dropping <strong>37 unique sanctioned wallets</strong> (including 35 of Blender.io's 45 unique Bitcoin addresses and 2 of Garantex's 3 TRON addresses).</li>
          <li><strong>Multi-chain canonicalization closes the remaining 18.75% recall gap:</strong> On a 100-query multi-chain benchmark (80 sanctioned queries including lowercase EVM RPC log addresses, 10 checksum-corrupted inputs, 10 benign RWA/stablecoin contracts), naive <code>sdn.csv</code> + raw string matching caught just <strong>35.00%</strong> (52 FN), <code>sdn.xml</code> + raw string matching caught <strong>81.25%</strong> (missing all 15 lowercase ETH log queries), and <strong><code>sdn.xml</code> + EIP-55 / Base58Check canonicalization achieved 100.00% recall with 0 false positives</strong> while rejecting 10/10 corrupted checksums prior to lookup.</li>
          <li><strong>Entity-name fuzzy threshold trade-off:</strong> Evaluating 5 configurations across 40 entity queries (16 sanctioned aliases/typos + 24 benign counterparties including all 15 SFC/HKMA-licensed HK institutions) shows exact string matching achieves only <strong>31.25% recall</strong>, a loose <code>0.65</code> threshold achieves <strong>100.00% recall</strong> at a <strong>12.50% false-positive rate</strong> (flagging benign lookalikes such as <em>Lazarus Asset Management</em>), and a <code>0.82</code> threshold delivers <strong>100.00% precision (0% FP on all 15 HK licensees)</strong> at <strong>81.25% recall</strong> — motivating a two-tier <code>0.65</code> analyst queue + <code>0.82</code> auto-hold policy.</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Primary sanctions snapshot:</strong> U.S. Treasury OFAC Specially Designated Nationals publication (<code>Publish_Date: 12/02/2026</code>, <code>Record_Count: 19,630</code>), comparing same-day <code>sdn.xml</code> (<code>Last-Modified: 2026-12-02 14:33:16 GMT</code>) against <code>sdn.csv</code> (<code>Last-Modified: 2026-12-02 14:33:19 GMT</code>). Archived in <code>evidence/2026-12-02_ofac_sdn_three_entities.json</code>.</li>
          <li><strong>Verified address corpus (67 rows):</strong> 66 official OFAC XML digital currency address rows across <code>ETH</code> (15), <code>XBT</code> (47 fields / 46 unique; <code>3F6bbvS1krsc1qR8FsbTDfYQyvkMm3QvmR</code> appears twice under XML field UIDs <code>151501</code> and <code>151507</code>), <code>USDT</code> Omni (1), and <code>TRX</code> (3), plus 1 official HKMA-licensed <code>HKDAP</code> contract from Anchorpoint's FAQ (<code>0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA</code>).</li>
          <li><strong>Benign counterparty set (24 entities):</strong> All 13 SFC-licensed VATP legal names (updated 16 Oct 2026), both HKMA Cap. 656 stablecoin licensees (revised 23 Apr 2026), and 9 lookalike non-sanctioned organizations (e.g., <em>Blender Foundation</em>, <em>Blender Institute B.V.</em>, <em>Lazarus Asset Management Limited</em>, <em>Garant Logistics Europe GmbH</em>).</li>
          <li><strong>Evidence boundary:</strong> Presence on OFAC's SDN list establishes official U.S. designation of those exact strings as of 2026-12-02; it does not imply nexus with any Hong Kong licensed institution, and unverified third-party explorer tags are segregated from primary regulator evidence.</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Zero-dependency cryptographic validation (<code>tools/address_check.py</code>):</strong>
            <ul>
              <li><em>Ethereum (EIP-55):</em> Implements pure-Python 24-round Keccak-f[1600] (original <code>0x01</code> Keccak padding, distinct from NIST SHA-3 <code>0x06</code>) so mixed-case checksum verification and canonical lowercasing run identically with or without <code>eth_utils</code> installed.</li>
              <li><em>Bitcoin, Omni USDT &amp; TRON:</em> Implements Base58Check double-SHA256 checksum verification plus version-byte enforcement (<code>0x00</code> BTC P2PKH, <code>0x05</code> BTC/Omni P2SH, <code>0x41</code> TRON mainnet) and Bech32 (<code>bc1</code>) polymod verification.</li>
            </ul>
          </li>
          <li><strong>Entity-name normalization &amp; composite similarity (<code>tools/sdn_screener.py</code>):</strong> Strips Unicode diacritics (e.g., Estonian <code>O&Uuml;</code> &rarr; <code>ou</code>), removes corporate legal suffixes (<code>Limited</code>, <code>LLC</code>, <code>O&Uuml;</code>, <code>GmbH</code>, <code>B.V.</code>) so benign firms sharing legal boilerplate do not collide, and computes a weighted similarity <code>0.45 &times; TokenSortRatio + 0.35 &times; FullCoreRatio + 0.20 &times; LeadIdentifierRatio</code>.</li>
          <li><strong>Why this method (and rejected alternatives):</strong> Raw Levenshtein distance on unnormalized strings produced severe false positives between unrelated companies ending in <code>Europe Limited</code> or <code>Hong Kong Limited</code>; pure exact matching missed 11 of 16 realistic alias/punctuation/diacritic variants.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results</h2>

        <h3>6.1 Ingestion Truncation Audit &amp; Multi-Chain Address Pipeline Recall</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Left: OFAC's 1,000-character sdn.csv remarks cap drops 77.8% of Blender.io's unique Bitcoin addresses (35 of 45 missed) and 16.7% of Garantex's addresses (2 of 12 missed). Right: Switching to sdn.xml + canonical multi-chain validation lifts sanctioned-query recall from 35.0% to 100.0% at zero false-positive cost.</div>
        <figure>
          <img src="../assets/ofac/fig1_ofac_truncation_and_pipeline_recall.png" alt="Two-panel chart showing OFAC sdn.csv address truncation counts by entity on the left and multi-chain address screening recall across four pipelines on the right" loading="lazy" />
          <figcaption>Source: sdn_screener.py audit of official OFAC SDN XML vs CSV (Publish_Date 12/02/2026, n = 66 XML fields / 65 unique addresses; 100-query screening suite).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>SDN Entity</th><th class="num">UID</th><th>Programs</th><th class="num">XML Fields</th><th class="num">XML Unique</th><th class="num">Full Remark Length</th><th class="num">CSV Kept</th><th class="num">CSV Dropped (FN Rate)</th></tr>
            </thead>
            <tbody>{''.join(trunc_trs)}</tbody>
          </table>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Address Screening Pipeline</th><th class="num">Sanctioned Hits</th><th class="num">False Neg.</th><th class="num">False Pos.</th><th class="num">Bad Checksums Caught</th><th class="num">Recall</th><th class="num">Precision</th></tr>
            </thead>
            <tbody>{''.join(pipe_trs)}</tbody>
          </table>
        </div>

        <h3>6.2 Entity-Name Fuzzy Screening Threshold Sensitivity</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Lowering the composite name-similarity cutoff from 0.82 to 0.65 captures heavily abbreviated aliases (100.0% vs 81.25% recall) but introduces a 12.5% false-positive rate on benign lookalikes (such as Lazarus Asset Management and Blender Foundation), illustrating why production AML engines separate auto-blocking (&ge;0.82) from manual L1 review (0.65–0.81).</div>
        <figure>
          <img src="../assets/ofac/fig2_name_screening_threshold_tradeoff.png" alt="Line chart of sanctioned name recall, alert precision, and benign false-positive rate across similarity thresholds 0.65, 0.75, 0.82, and 0.90" loading="lazy" />
          <figcaption>Source: sdn_screener.py evaluation on 40-entity benchmark (16 sanctioned variants, 24 benign HK-licensed &amp; lookalike entities).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Screening Configuration</th><th class="num">Cutoff</th><th class="num">TP</th><th class="num">FN</th><th class="num">FP</th><th class="num">Recall</th><th class="num">Precision</th><th class="num">F1</th><th class="num">Benign FPR</th></tr>
            </thead>
            <tbody>{''.join(sweep_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Sensitivity &amp; Test Coverage</h2>
        <ul>
          <li><strong>67 / 67 deterministic cryptographic verification:</strong> Running <code>python3 hk-regulatory-research/03_*/tools/address_check.py</code> validates all 16 ETH EIP-55 addresses and all 51 Base58Check BTC/Omni/TRX addresses in the multi-chain verification table with <strong>0 checksum errors</strong>.</li>
          <li><strong>Automated unit tests (7/7 passing across 2 test suites in &lt;0.1s):</strong>
            <ul>
              <li><code>tools/test_address_tools.py</code> (3/3): Tests pure-Python Keccak-256 EIP-55 parity, Base58Check/Bech32 tamper rejection, and EVM ABI string/uint256 decoding.</li>
              <li><code>tools/test_sdn_screener.py</code> (4/4): Verifies exact <code>66 / 65 / 28 / 37</code> XML-vs-CSV truncation counts, case-insensitive ETH canonical collisions, 100% Pipeline D recall/precision, and monotonic false-positive decay across fuzzy thresholds <code>0.65 &rarr; 0.90</code>.</li>
            </ul>
          </li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Direct list screening vs. multi-hop exposure:</strong> Exact canonical matching detects designated SDN deposit addresses (0-hop) with zero false positives, but sanctioned actors routinely rotate fresh intermediary wallets within minutes. Detecting 1-to-N hop laundering requires graph clustering and peel-chain heuristics beyond static list matching.</li>
          <li><strong>Non-Latin scripts &amp; phonetic transliteration:</strong> Our ASCII NFKD + token-composite matcher handles European diacritics (<code>O&Uuml;</code>) and word reordering, but Cyrillic, Arabic, or Chinese aliases require dedicated transliteration dictionaries or phonetic embeddings.</li>
          <li><strong>Sample scope:</strong> The address audit focuses deeply on 3 representative OFAC crypto-designated entities (65 unique addresses) rather than ingesting commercial multi-jurisdiction lists (UN, EU, UK OFSI).</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12 (<code>address_check.py</code> uses Python standard library only; <code>sdn_screener.py</code> uses <code>pandas&gt;=2.2</code>, <code>numpy&gt;=1.26</code>, <code>matplotlib&gt;=3.9</code>).</p>
<pre><code>python3 hk-regulatory-research/03_*/tools/address_check.py      # verifies 67/67 EIP-55 &amp; Base58Check addresses (0 external deps)
python3 hk-regulatory-research/03_*/tools/sdn_screener.py       # generates truncation audit, 4-pipeline &amp; fuzzy sensitivity CSVs + PNGs
python3 hk-regulatory-research/03_*/tools/test_address_tools.py # runs 3/3 cryptographic &amp; ABI unit tests
python3 hk-regulatory-research/03_*/tools/test_sdn_screener.py  # runs 4/4 truncation &amp; screening unit tests</code></pre>
        <p>Expected output: <code>total_xml_unique_addresses: 65, total_csv_dropped_unique: 37, overall_csv_truncation_fn_rate_pct: 56.92</code>, Pipeline D <code>recall_pct: 100.0</code>, and <code>OK</code> across all 7 unit tests.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Code &amp; Deliverables</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{tools_url}" target="_blank" rel="noopener">View Screener &amp; Validator Code</a>
          <a class="btn btn-secondary" href="{code_url}/outputs" target="_blank" rel="noopener">Download Audit CSVs &amp; JSON</a>
          <a class="btn btn-secondary" href="hk-regulatory-register.html">Explore HK VATP Register</a>
        </div>
        <p class="section-note">Delivered as zero-key CLI audit scripts and committed CSV/JSON evidence packs rather than a public web lookup endpoint to avoid hosting compliance-sensitive query logs.</p>
      </section>
"""
    return render_page_shell(
        slug="ofac-compliance.html",
        title_tag="F3: OFAC SDN Sanctions Screening & Multi-Chain Compliance Audit",
        meta_desc="Empirical audit of OFAC sdn.csv 1,000-character truncation (56.92% false-negative address drop vs sdn.xml), zero-dependency Keccak-256/Base58Check canonical screening, and entity-name fuzzy threshold sensitivity.",
        eyebrow="Flagship F3 · Compliance & Sanctions Data · Personal Project",
        h1="OFAC SDN Screening &amp; Multi-Chain Compliance Audit",
        lead="Quantifying silent false negatives in legacy OFAC CSV feeds (37 of 65 unique addresses dropped), verifying 67/67 multi-chain cryptographic checksums, and benchmarking fuzzy counterparty-name thresholds against Hong Kong licensed institutions.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=code_url,
    )


# ============================================================================
# F4: Industrial Vision QC — Real Metal Casting Defect Inspection
# ============================================================================
def build_f4_page() -> str:
    sens_rows = _read_csv(ASSETS_DIR / "vision" / "sensitivity_800_heldout.csv")
    default_r = next(r for r in sens_rows if r["config_id"] == "C2_Balanced_Default")
    ablation_r = next(r for r in sens_rows if r["config_id"] == "A1_No_Rim_Ablation")

    sens_trs = []
    for r in sens_rows:
        is_def = r["config_id"] == "C2_Balanced_Default"
        b1, b2 = ("<strong>", "</strong>") if is_def else ("", "")
        sens_trs.append(
            f"<tr><td>{b1}{html.escape(r['configuration'])}{b2}</td>"
            f"<td class='num'>{r['pit_peak_th']} / {r['lip_peak_th']}</td>"
            f"<td class='num'>{r['rim_area_th']} / {r['rim_rough_th']}</td>"
            f"<td class='num'>{r['tp']}</td>"
            f"<td class='num'>{r['tn']}</td>"
            f"<td class='num'>{r['fp']}</td>"
            f"<td class='num'>{r['fn']}</td>"
            f"<td class='num'>{float(r['accuracy_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['precision_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['recall_pct']):.2f}%</td>"
            f"<td class='num'>{b1}{float(r['f1_pct']):.2f}%{b2}</td></tr>"
        )

    hero_btns = (
        f'<a class="btn btn-primary" href="{SITE_VISION}" target="_blank" rel="noopener">Open Interactive Showcase</a>'
        f'<a class="btn btn-secondary" href="{REPO_VISION}" target="_blank" rel="noopener">View Source Repository</a>'
        '<a class="btn btn-secondary" href="../index.html">Back to Portfolio</a>'
    )
    kpis_html = f"""
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{float(default_r['f1_pct']):.2f}% F1</div>
          <div class="kpi-lbl">800 Unseen Real Castings</div>
          <div class="kpi-meta">Acc {float(default_r['accuracy_pct']):.2f}% · Prec {float(default_r['precision_pct']):.2f}% · Rec {float(default_r['recall_pct']):.2f}%</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">+13.37 pp</div>
          <div class="kpi-lbl">Rim-Detector Recall Lift</div>
          <div class="kpi-meta">{float(ablation_r['recall_pct']):.2f}% &rarr; {float(default_r['recall_pct']):.2f}% (+71 defects)</div>
        </a>
        <a class="kpi-card" href="#methodology">
          <div class="kpi-val">~10–12 ms</div>
          <div class="kpi-lbl">CPU Latency per 512&times;512</div>
          <div class="kpi-meta">~80–95 FPS · Zero GPU / neural weights</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">5 Configs / 7 Tests</div>
          <div class="kpi-lbl">Sensitivity &amp; Unit Suite</div>
          <div class="kpi-meta">60 real JPEGs committed in Git</div>
        </a>"""

    svg_html = render_svg_flow(
        "F4 Real Metal Casting Polar AOI Architecture",
        [
            ("1. ACQUISITION", "512x512 Grayscale", "Pilot Technocast data", "CLAHE + Gaussian blur"),
            ("2. LOCALIZATION", "Dual-Center Fit", "Ellipse cavity center", "1st-harmonic outer rim"),
            ("3. POLAR AOI", "360xR Unwrap", "Outlier-clipped bg", "Pinhole + lip + rim"),
            ("4. VALIDATION", "800 Held-Out Split", "5 threshold configs", "7/7 real-image tests"),
            ("5. PRESENTATION", "PASS/FAIL + UI", "CSV metrology report", "Streamlit + Pages demo"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Engineering question:</strong> Can a purely geometric, rule-based OpenCV pipeline reliably localize surface blowholes, inner-lip cavities, and outer-rim casting flash on real machined metal pump impellers — separating true casting defects from concentric lathe-turning marks at &gt;80 FPS on a single CPU core without labeled deep-learning training sets?</p>
        <p><strong>Why it matters:</strong> On early production runs or high-mix foundry lines, thousands of labeled defect images are rarely available on day one, and quality engineers require deterministic, physically interpretable reject criteria (millimeter tolerances, contrast residuals, and defect pixel areas) rather than opaque black-box scores.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>Out-of-sample benchmark on 800 unseen factory castings (benchmark run 2026-12-14):</strong> Evaluated strictly on the held-out split (<code>269 ok_front</code> + <code>531 def_front</code>) of the Pilot Technocast submersible pump impeller dataset, the balanced production configuration (<code>C2</code>) achieved <strong>{float(default_r['accuracy_pct']):.2f}% Accuracy</strong>, <strong>{float(default_r['precision_pct']):.2f}% Precision</strong>, <strong>{float(default_r['recall_pct']):.2f}% Recall</strong>, and <strong>{float(default_r['f1_pct']):.2f}% F1</strong> (<code>TP={default_r['tp']}, TN={default_r['tn']}, FP={default_r['fp']}, FN={default_r['fn']}</code>) at <strong>~10.2–12.4 ms per 512&times;512 image</strong> on CPU.</li>
          <li><strong>Why polar rotational-median filtering works:</strong> Unwrapping circular castings into polar coordinates (<code>&theta; &times; r</code>) turns circular lathe grooves and radial lighting falloff into vertical columns that an outlier-clipped angular filter subtracts cleanly, exposing localized blowholes and rim burrs.</li>
          <li><strong>Honest trade-off &amp; ablation finding:</strong> Disabling the outer-rim burr detector (<code>A1</code> ablation) boosts precision to <strong>97.18%</strong> (cutting false positives from 58 down to 12) but drops recall by <strong>13.37 percentage points</strong> (<code>91.15% &rarr; 77.78%</code>, missing 71 edge-flash/chip castings). Unlike a supervised CNN (which can exceed 98% accuracy on this fixed dataset once trained on hundreds of labeled samples), zero-training classical AOI trades ~21.6% false-alarm review on high-chatter finishes for immediate day-one explainability.</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Primary dataset:</strong> <em>Casting Product Image Data for Quality Inspection</em> (Ravirajsinh Dabhi / Pilot Technocast, Kaggle CC0 / Open Data) — real top-down factory photographs (<code>512 &times; 512</code> grayscale/RGB JPEGs) of machined submersible pump impellers after sand-casting and face-turning (1,300 raw front-view images: 519 <code>ok_front</code>, 781 <code>def_front</code>).</li>
          <li><strong>Strict development vs. held-out split:</strong> Parameters in <code>config/config.yaml</code> were tuned exclusively on the first 250 images per class (500 tuning images). All headline metrics and sensitivity tables are computed on the remaining <strong>800 unseen held-out castings</strong> (<code>269 ok_front</code> = 33.6%, <code>531 def_front</code> = 66.4%). Additionally, <strong>60 stride-sampled held-out JPEGs</strong> (30 <code>ok</code>, 30 <code>def</code>, 1.6 MB) are committed directly in <code>data/test/</code> with full attribution (<code>data/ATTRIBUTION.md</code>) for instant repository reproduction.</li>
          <li><strong>Physical &amp; diagnostic definitions:</strong>
            <ul>
              <li><code>pixel_per_mm = 4.0</code>: Approximate fixture scale (~100 mm outer flange &asymp; 400 px), converting pixel radii into millimeter outer-flange and inner-cavity diameters.</li>
              <li><code>pit_peak</code> / <code>lip_peak</code>: Maximum positive dark-cavity intensity residual (0–255 scale) above the circular angular background inside a &ge;4 px (flange) or &ge;5 px (inner step) connected contour.</li>
              <li><code>rim_area_px</code> / <code>rim_roughness_px</code>: Total contour area of high-residual blobs and pixel count of high angular Sobel gradients (<code>|&part;I/&part;&theta;| &gt; 95</code>) along the outer machined rim.</li>
            </ul>
          </li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Dual-center parallax-corrected localization (<code>src/localization.py</code>):</strong> Because the recessed inner vane cavity sits physically lower than the raised machined flange, off-axis camera viewing creates a 2–8 px perspective offset between their centers. Fitting an ellipse to the inner cavity hull <code>(cx_in, cy_in)</code> and separately refining the outer machined rim <code>(cx_out, cy_out)</code> via 2-iteration first-harmonic polar gradient centering prevents inner-edge shadows from leaking into the flange mask.</li>
          <li><strong>Two-pass outlier-clipped angular background (<code>src/defect_detection.py</code>):</strong> In polar space (<code>360&deg; &times; max_r</code>), a standard Gaussian mean smears bright/dark blowholes along <code>&theta;</code>. Clipping pixels deviating by <code>&gt;18</code> gray levels on pass 1 before smoothing with a <code>35&deg;</code> circularly wrapped kernel on pass 2 preserves sharp pit contrast while erasing 360&deg; concentric lathe rings.</li>
          <li><strong>Rejected alternatives:</strong> (1) Rejected global Otsu / Canny contour thresholding in Cartesian space because circular machining grooves triggered hundreds of false contours per part; (2) rejected synthetic geometric test shapes (deleted <code>synthetic_data.py</code> entirely) because synthetic circles fail to test specular metal glare and 3D cavity parallax.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results</h2>

        <h3>6.1 Four-Stage Polar AOI Inspection on Real Impeller Casting</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Unwrapping cast_def_0_4026.jpeg into dual-center polar space flattens concentric machining rings into vertical bands (Panel 2); subtracting the outlier-clipped angular background isolates four true edge and inner-lip cavities in amber (Panel 3) and maps exact bounding boxes back onto the Cartesian part (Panel 4).</div>
        <figure>
          <img src="../assets/vision/fig1_real_casting_aoi_pipeline.png" alt="Four-panel progression showing raw 512x512 metal impeller casting, dual-center polar unwrap, angular residual mask with lathe marks removed, and final FAIL bounding boxes" loading="lazy" />
          <figcaption>Source: benchmark_sensitivity.py on real held-out impeller casting cast_def_0_4026.jpeg from data/test/ (Pilot Technocast dataset).</figcaption>
        </figure>

        <h3>6.2 Held-Out Confusion Matrix (n = 800) &amp; Threshold / Ablation Sensitivity</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Left: On 800 unseen castings, C2 Default catches 484 of 531 defective parts (91.15% recall) with 58 false alarms on rough lathe finishes. Right: Tightening thresholds (C3, C4) raises precision above 92% at the cost of missing hairline pinholes, while disabling the outer-rim detector (A1) proves rim inspection contributes +13.37 percentage points of defect recall.</div>
        <figure>
          <img src="../assets/vision/fig2_casting_sensitivity_and_confusion.png" alt="Left panel shows 800-image held-out confusion matrix with TP 484, FN 47, FP 58, TN 211; right panel compares recall, precision, and F1 across 5 threshold and ablation configs" loading="lazy" />
          <figcaption>Source: sensitivity_800_heldout.csv evaluated on 800 unseen castings (269 ok_front, 531 def_front; benchmarked 2026-12-14).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Configuration</th><th class="num">Pit / Lip Thresh</th><th class="num">Rim Area / Grad</th><th class="num">TP</th><th class="num">TN</th><th class="num">FP</th><th class="num">FN</th><th class="num">Acc</th><th class="num">Precision</th><th class="num">Recall</th><th class="num">F1</th></tr>
            </thead>
            <tbody>{''.join(sens_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Sensitivity &amp; Test Coverage</h2>
        <ul>
          <li><strong>Strict unseen held-out evaluation:</strong> 800 castings untouched during threshold selection, reported across 4 monotonic sensitivity tiers (<code>C1..C4</code>) plus 1 structural ablation (<code>A1</code>).</li>
          <li><strong>Automated unit tests on real castings (<code>tests/test_qc_pipeline.py</code> — 7/7 passing in 0.16s):</strong>
            <ul>
              <li>Verifies clean casting <code>cast_ok_0_661.jpeg</code> passes dimensional &amp; surface checks with 0 false defects.</li>
              <li>Verifies flange blowhole detection (<code>cast_def_0_4708.jpeg</code>), combined pinhole + rim-burr detection (<code>cast_def_0_4971.jpeg</code>), and inner-lip cavity localization (<code>cast_def_0_4026.jpeg</code>).</li>
              <li>Verifies dual-center concentricity offset bounds (<code>&le;3.0 mm</code> on <code>cast_ok_0_8079.jpeg</code>), polar diagnostic tensor shapes, and graceful <code>part_not_localized</code> FAIL handling on empty frames.</li>
            </ul>
          </li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Rotational-symmetry assumption:</strong> Polar angular background subtraction relies on the inspected surface being approximately circular (impellers, bearings, flanges, valve seats). Non-axisymmetric brackets or rectangular housings require template registration instead of <code>warpPolar</code>.</li>
          <li><strong>Rim shadow &amp; chamfer false positives (21.56% FPR on <code>ok_front</code>):</strong> Out of 58 false positives in <code>C2</code>, 46 originate in the outer-rim detector due to uneven side-lighting and bevel-chamfer glare. Production deployment would pair coaxial ring lighting with a lightweight second-stage CNN crop classifier on flagged ROIs.</li>
          <li><strong>Unverified physical camera intrinsics:</strong> Because Pilot Technocast published pixel images without a checkerboard calibration target, <code>pixel_per_mm = 4.0</code> is a nominal scale factor; physical metrology deployment requires a NIST-traceable gauge ring calibration.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12 with <code>opencv-python-headless&gt;=4.10</code>, <code>numpy&gt;=1.26</code>, <code>pandas&gt;=2.2</code>, <code>pyyaml&gt;=6.0</code>, and <code>streamlit&gt;=1.38</code>. Clone <code>industrial-vision-qc</code> (includes 60 real test castings in <code>data/test/</code>):</p>
<pre><code>git clone https://github.com/Coderplayer66/industrial-vision-qc.git
cd industrial-vision-qc
python3 -m src.main                      # inspects 60 real castings -> outputs/reports/inspection_report.csv
python3 src/benchmark_sensitivity.py     # runs 5-config sensitivity grid &amp; renders diagnostic PNGs
python3 tests/test_qc_pipeline.py        # runs 7/7 unit tests on real casting fixtures
streamlit run app.py                     # optional: launches interactive threshold &amp; ROI inspector</code></pre>
        <p>Expected output: 60 annotated real casting PNGs in <code>outputs/images/</code>, CSV metrology log in <code>outputs/reports/inspection_report.csv</code>, and <code>Ran 7 tests in 0.16s ... OK</code>.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Code &amp; Live Showcase</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{SITE_VISION}" target="_blank" rel="noopener">Open Interactive Visual Showcase</a>
          <a class="btn btn-secondary" href="{REPO_VISION}" target="_blank" rel="noopener">View GitHub Repository</a>
          <a class="btn btn-secondary" href="../index.html">Return to Portfolio</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="industrial-vision-qc.html",
        title_tag="F4: Industrial Vision QC — Real Metal Casting AOI",
        meta_desc="Explainable OpenCV polar rotational-median defect detection benchmarked on 800 unseen real submersible pump impeller castings (90.21% F1, 86.88% Accuracy, ~10-12 ms CPU latency, 5-config sensitivity & rim ablation).",
        eyebrow="Flagship F4 · Computer Vision & Industrial AOI · Personal Project",
        h1="Industrial Vision QC — Real Metal Casting AOI",
        lead="Dual-center parallax-corrected localization and polar rotational-median filtering for real machined metal pump impellers — benchmarked out-of-sample on 800 unseen factory castings at ~10–12 ms per frame on CPU.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=REPO_VISION,
    )


# ============================================================================
# Secondary Index 1: TokenSim — ARB vs. ONDO Unlock Event Study & Supply Model
# ============================================================================
def build_tokensim_page() -> str:
    ts_dir = ROOT / "rwa-tokenomics" / "03_tokensim_arbitrum"
    summ = json.loads((ts_dir / "data" / "simulation_summary.json").read_text(encoding="utf-8"))
    scen_rows = _read_csv(ts_dir / "data" / "arb_scenario_comparison.csv")
    comp_rows = _read_csv(ts_dir / "data" / "arb_vs_ondo_comparison.csv")
    ev = summ["event_study_summary"]

    scen_trs = []
    for r in scen_rows:
        scen_trs.append(
            f"<tr><td><strong>{html.escape(r['scenario'])}</strong></td>"
            f"<td class='num'>{float(r['terminal_circulating_b']):.2f}B</td>"
            f"<td class='num'>{float(r['cliff_m12_overhang_pct']):.2f}%</td>"
            f"<td class='num'>${float(r['terminal_p10_usd']):.3f}</td>"
            f"<td class='num'><strong>${float(r['terminal_median_usd']):.3f}</strong></td>"
            f"<td class='num'>${float(r['terminal_p90_usd']):.3f}</td>"
            f"<td class='num'>{float(r['prob_below_tge_price_pct']):.1f}%</td></tr>"
        )

    comp_trs = []
    for r in comp_rows:
        comp_trs.append(
            f"<tr><td><strong>{html.escape(r['token'])}</strong></td>"
            f"<td>{html.escape(r['tge_date'])}</td>"
            f"<td class='num'>{float(r['tge_circulating_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['m12_overhang_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['m24_overhang_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['peak_weighted_overhang_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['m48_circulating_pct']):.2f}%</td>"
            f"<td class='num neg'>{float(r['terminal_median_return_vs_tge_pct']):+.1f}%</td></tr>"
        )

    code_url = f"{REPO_WEB3}/tree/main/rwa-tokenomics/03_tokensim_arbitrum"
    data_url = f"{REPO_WEB3}/tree/main/rwa-tokenomics/03_tokensim_arbitrum/data"

    hero_btns = (
        f'<a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View Source Code</a>'
        f'<a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Inspect Event-Study CSVs</a>'
        '<a class="btn btn-secondary" href="../index.html#index">Back to Index</a>'
    )
    kpis_html = f"""
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{ev['event_count']} Unlocks</div>
          <div class="kpi-lbl">Real ARB Event Windows</div>
          <div class="kpi-meta">ETH-adjusted excess {ev['avg_excess_return_vs_eth_pct']:+.2f}%</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">r = {ev['corr_overhang_vs_excess_return']:.4f}</div>
          <div class="kpi-lbl">Overhang vs Excess Return</div>
          <div class="kpi-meta">Weak linear effect (pre-hedged)</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{summ['cliff_month12_raw_overhang_pct']:.1f}%</div>
          <div class="kpi-lbl">Month-12 Cliff Overhang</div>
          <div class="kpi-meta">1.14B ARB (71.98% weighted)</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">4 Scenarios / 5 Tests</div>
          <div class="kpi-lbl">500-Path Monte Carlo</div>
          <div class="kpi-meta">ARB vs ONDO comparison</div>
        </a>"""

    svg_html = render_svg_flow(
        "TokenSim Unlock Event Study & Monte Carlo Architecture",
        [
            ("1. INGESTION", "ARB/ETH + Schedules", "CoinGecko historical", "48m vesting tranches"),
            ("2. COHORT MODEL", "Sell-Propensity Weights", "Investor vs DAO vs Team", "Staking sink dynamics"),
            ("3. SIMULATION", "Event Study + 500 MC", "43 unlock windows", "Order-book absorption"),
            ("4. VALIDATION", "4 Macro Scenarios", "Supply conservation", "5/5 unit tests passing"),
            ("5. PRESENTATION", "Charts + Streamlit", "Fan & overhang PNGs", "Static research page"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Research question:</strong> Do scheduled cliff and linear token unlocks systematically depress post-unlock excess returns relative to ETH, and how differently do linear post-cliff schedules (Arbitrum <code>ARB</code>) behave versus discrete annual step-cliffs (Ondo <code>ONDO</code>) under stress liquidity regimes?</p>
        <p><strong>Why it matters:</strong> Low-float, high-FDV token launches dominate crypto market structure. Treasury teams, market makers, and tokenomics researchers need empirical event-study evidence — separated clearly from parametric supply simulations — to size hedging windows around major cliffs.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <div class="callout"><strong>Research disclaimer:</strong> Combines an empirical historical event study (43 realized ARB unlock dates adjusted against ETH) with a parametric Monte Carlo supply-absorption model. Parametric price fan charts illustrate structural supply sensitivity, not price forecasts.</div>
        <ul>
          <li><strong>Honest empirical finding — scheduled unlocks are largely priced in ahead of settlement:</strong> Across <strong>{ev['event_count']} realized ARB unlock windows</strong>, average raw 7-day forward return was <strong>{ev['avg_raw_fwd_return_pct']:+.2f}%</strong> (average window MaxDD <strong>{ev['avg_window_max_drawdown_pct']:.2f}%</strong>), but after subtracting contemporaneous ETH beta, average 7-day excess return shrank to <strong>{ev['avg_excess_return_vs_eth_pct']:+.2f}%</strong>, and linear correlation between overhang size and ETH-adjusted return was near zero (<strong>r = {ev['corr_overhang_vs_excess_return']:.4f}</strong>). Publicly known unlock calendars are pre-hedged via perpetual shorts days to weeks before the cliff date.</li>
          <li><strong>Structural overhang contrast (ARB vs. ONDO):</strong> ARB's March 2024 Month-12 cliff released <strong>1.142B ARB</strong> (<strong>104.41%</strong> raw float overhang / <strong>71.98%</strong> propensity-weighted overhang) followed by <strong>92.65M ARB/month</strong> steady linear dilution (~2–4% monthly overhang). By contrast, ONDO's annual step-cliff architecture concentrates dilution into four discrete spikes (<strong>209.75%</strong> raw / <strong>110.46%</strong> weighted at Month 12; <strong>82.50%</strong> raw at Month 24).</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Historical market series:</strong> Daily ARB and ETH USD close prices (March 2023 TGE through late 2026, <code>n = 43</code> monthly unlock evaluation dates archived in <code>data/arb_historical_event_study.csv</code>).</li>
          <li><strong>Vesting schedule parameters:</strong> Official Arbitrum Foundation &amp; Ondo token allocation disclosures (10.0B max supply each; ARB 12.75% TGE float, 12-month cliff + 36-month monthly linear vesting for Team [26.94%] and Investors [17.53%]; ONDO 14.20% TGE float with annual step releases at M12, M24, M36, M48).</li>
          <li><strong>Key metric definitions:</strong>
            <ul>
              <li><code>Raw Overhang (%)</code>: <code>Newly_Unlocked_Tokens_t / Prior_Liquid_Float_(t-1) &times; 100</code>.</li>
              <li><code>Weighted Sell Overhang (%)</code>: Applies cohort sell-propensity weights (Early Investors &gt; Team/Advisors &gt; Ecosystem DAO Treasury) net of staking/lockup sinks.</li>
              <li><code>7d Excess Return vs. ETH</code>: <code>Return_ARB[t, t+7] - Return_ETH[t, t+7]</code>, isolating idiosyncratic unlock pressure from L1/L2 market beta.</li>
            </ul>
          </li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Two-track separation (Empirical vs. Parametric):</strong> Explicitly separates historical event-study regressions on realized CoinGecko market data (<code>LIVE_MARKET_ETH_ADJUSTED</code>) from the 48-month, 500-path geometric Brownian + order-book depth impact simulator (<code>tokensim/model.py</code>).</li>
          <li><strong>Four macro liquidity regimes (<code>tokensim/scenarios.py</code>):</strong> Evaluates identical vesting schedules under <em>Base Case</em>, <em>Bull Market</em> (high L2 fee burn/staking sink &amp; deep order books), <em>Bear / Risk-Off</em> (thin depth &amp; elevated investor sell propensity), and <em>Black Swan</em> liquidity shock.</li>
          <li><strong>Rejected alternatives:</strong> Rejected constant-percentage price-impact multipliers that ignore time-varying liquid float; rejected reporting raw unadjusted token returns as "unlock impact" without stripping out ETH market beta.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results</h2>

        <h3>6.1 ARB 48-Month Monte Carlo Supply-Absorption Fan Chart</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Under the Base Case (500 paths), the Month-12 cliff creates a visible step-down in the deterministic drift baseline and widens the P10–P90 dispersion band ($0.285 to $2.971 terminal range; 64.0% of paths finish below the $1.25 TGE reference price).</div>
        <figure>
          <img src="../assets/arb_monte_carlo_fan.png" alt="500-path Monte Carlo simulated ARB price absorption fan chart from 2023 to 2027 showing Month-12 cliff step-down and P10 to P90 bands" loading="lazy" />
          <figcaption>Source: run_simulation.py (500 Monte Carlo paths, 48-month horizon, Base Case balanced adoption parameters).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>ARB Scenario (500 Paths Each)</th><th class="num">Terminal Float</th><th class="num">M12 Raw Overhang</th><th class="num">Terminal P10</th><th class="num">Terminal Median</th><th class="num">Terminal P90</th><th class="num">Prob(&lt; TGE $1.25)</th></tr>
            </thead>
            <tbody>{''.join(scen_trs)}</tbody>
          </table>
        </div>

        <h3>6.2 Vesting Architecture Comparison: ARB (Linear) vs. ONDO (Annual Step Cliffs)</h3>
        <div class="takeaway"><strong>What this tells you:</strong> ARB concentrates acute overhang into a single Month-12 event (72.0% weighted) followed by low ~2–4% monthly linear releases, whereas ONDO repeats discrete 19–110% weighted overhang shocks every 12 months through Month 48.</div>
        <figure>
          <img src="../assets/arb_vs_ondo_overhang.png" alt="Line chart comparing weighted sell overhang percentage over 48 months post-TGE for ARB linear vesting versus ONDO annual step tranches" loading="lazy" />
          <figcaption>Source: arb_vs_ondo_comparison.csv generated by run_simulation.py (48 months post-TGE).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Token</th><th>TGE Date</th><th class="num">TGE Float</th><th class="num">M12 Raw Overhang</th><th class="num">M24 Raw Overhang</th><th class="num">Peak Weighted Overhang</th><th class="num">M48 Float</th><th class="num">Base Median vs TGE</th></tr>
            </thead>
            <tbody>{''.join(comp_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Sensitivity &amp; Test Coverage</h2>
        <ul>
          <li><strong>4-Scenario stress grid:</strong> Reports full P10 / P50 / P90 distributions across <em>Base</em>, <em>Bull</em>, <em>Bear</em>, and <em>Black Swan</em> assumptions (Table 6.1) rather than cherry-picking a single trajectory.</li>
          <li><strong>Automated unit tests (<code>tests/test_tokensim.py</code> — 5/5 passing):</strong> Verifies strict 10.0B supply cap conservation across all 48 months, exact Month-12 cliff jump math, monotonic sell-pressure price impact, deterministic RNG seed reproducibility, and event-study excess-return calculation.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Pre-unlock derivatives front-running:</strong> Measuring spot returns on `[t, t+7]` after the unlock date misses anticipation drawdowns occurring `[t-30, t-1]` via OTC forwards and perpetual funding compression.</li>
          <li><strong>Unobservable OTC &amp; market-maker loans:</strong> Cohort sell-propensity weights are calibrated priors; actual VC distribution schedules often route through private OTC blocks or structured call-option market-making agreements that dampen immediate spot book impact.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12 with <code>numpy&gt;=1.26</code>, <code>pandas&gt;=2.2</code>, <code>matplotlib&gt;=3.9</code>, and optional <code>streamlit&gt;=1.38</code>.</p>
<pre><code>cd rwa-tokenomics/03_tokensim_arbitrum
python3 run_simulation.py                             # runs 43-window event study + 500-path MC &amp; exports CSVs/PNGs
python3 -m unittest discover -s tests -v              # runs 5/5 supply-conservation &amp; simulation unit tests
streamlit run app.py                                  # optional: interactive cohort propensity &amp; cliff simulator</code></pre>
        <p>Expected output: JSON summary (<code>event_count: 43, cliff_month12_raw_overhang_pct: 104.41</code>), 6 CSV tables in <code>data/</code>, 4 PNG charts in <code>charts/</code>, and <code>Ran 5 tests ... OK</code>.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Code &amp; Deliverables</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View TokenSim Source</a>
          <a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Download Event-Study &amp; Scenario CSVs</a>
          <a class="btn btn-secondary" href="../index.html#index">Return to Project Index</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="tokensim-unlock.html",
        title_tag="TokenSim — ARB vs. ONDO Unlock Event Study & Supply Simulator",
        meta_desc="Empirical 43-window ETH-adjusted ARB token unlock event study paired with a 48-month, 500-path Monte Carlo vesting overhang simulator comparing ARB linear vesting against ONDO step cliffs.",
        eyebrow="Project Index · Quantitative Tokenomics · Personal Project",
        h1="TokenSim — ARB vs. ONDO Unlock Event Study &amp; Supply Model",
        lead="Testing whether scheduled token unlocks cause post-unlock negative excess returns across 43 realized ARB events, paired with a 500-path Monte Carlo overhang model comparing linear vs. annual step-cliff vesting.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=code_url,
    )


# ============================================================================
# Secondary Index 2: Hong Kong Virtual Asset Regulatory Register & Cap. 615 Timeline
# ============================================================================
def build_reg_register_page() -> str:
    render_regulatory_chart()
    vatp_csv = ROOT / "hk-regulatory-research" / "01_香港虚拟资产公开生态图" / "csv" / "01_持牌VATP.csv"
    frs_csv = ROOT / "hk-regulatory-research" / "01_香港虚拟资产公开生态图" / "csv" / "05_稳定币持牌人.csv"
    vatp_rows = _read_csv(vatp_csv)
    frs_rows = _read_csv(frs_csv)

    # Pure English extraction from primary official columns (zero CJK characters rendered)
    vatp_trs = []
    for r in vatp_rows:
        ce = r["中央编号 CE Reference"].strip()
        eng_name = r["公司英文名称"].strip()
        plat = r["平台名称"].strip()
        lic_date = r["发牌日期（原文 dd/mm/yyyy）"].strip()
        src_url = r["英文来源 URL"].strip()
        updated = r["来源页最后更新（英文页原文）"].strip()
        vatp_trs.append(
            f"<tr><td><code>{html.escape(ce)}</code></td>"
            f"<td><strong>{html.escape(plat)}</strong></td>"
            f"<td>{html.escape(eng_name)}</td>"
            f"<td class='num'>{html.escape(lic_date)}</td>"
            f"<td>Formally Licensed (SFC)</td>"
            f"<td><a href='{html.escape(src_url)}' target='_blank' rel='noopener'>SFC List ({html.escape(updated)})</a></td></tr>"
        )

    frs_trs = []
    arch_notes = {
        "FRS01": "JV of Standard Chartered (HK), HKT & Animoca Brands; public Ethereum Mainnet HKDAP beta contract verified (0x8762...d6cA).",
        "FRS02": "HSBC RedCoin (RCHKD) issued on private HSBC DLT ledger; distributed exclusively via PayMe & HSBC HK App (no public chain contract).",
    }
    for r in frs_rows:
        lic_no = r["牌照编号"].strip()
        name = r["持牌人名称（原文）"].strip()
        eff = r["生效日期（原文 dd/mm/yyyy）"].strip()
        rev = r["来源页修订日期（原文）"].strip()
        url = r["来源 URL"].strip()
        frs_trs.append(
            f"<tr><td><code>{html.escape(lic_no)}</code></td>"
            f"<td><strong>{html.escape(name)}</strong></td>"
            f"<td class='num'>{html.escape(eff)}</td>"
            f"<td>{html.escape(arch_notes.get(lic_no, 'Cap. 656 s.15(1) Licensee'))}</td>"
            f"<td><a href='{html.escape(url)}' target='_blank' rel='noopener'>HKMA ({html.escape(rev)})</a></td></tr>"
        )

    # All 14 statutory & register milestones translated cleanly from 02_事件时间线.csv
    milestones = [
        ("2022-10", "HKSAR Government", "Policy Statement on Development of Virtual Assets in HK (1.0)", "Foundational policy commitment establishing Hong Kong's statutory VA licensing trajectory.", "https://www.info.gov.hk/gia/general/202506/26/P2025062600269.htm"),
        ("2023-06", "SFC / Cap. 615", "Commencement of AMLO Virtual Asset Trading Platform (VATP) Regime", "Statutory VATP licensing regime took effect under the AML/CTF Ordinance (Cap. 615).", "https://www.info.gov.hk/gia/general/202612/02/P2026120200402.htm"),
        ("2025-02-19", "SFC", "Publication of 'A-S-P-I-Re' Virtual Asset Regulatory Roadmap", "Confirmed VATP perimeter did not yet cover standalone OTC or custody; mapped upcoming legislative pillars.", "https://www.sfc.hk/en/Welcome-to-the-Fintech-Contact-Point/Virtual-assets"),
        ("2025-06-26", "HKSAR Government", "Policy Statement 2.0 on Digital Asset Development ('LEAP' Framework)", "Announced comprehensive statutory framework across trading platforms, stablecoins, dealing, and custody.", "https://www.info.gov.hk/gia/general/202506/26/P2025062600269.htm"),
        ("2025-08-01", "HKMA / Cap. 656", "Commencement of Stablecoins Ordinance (Cap. 656)", "Fiat-referenced stablecoin issuance in Hong Kong became a regulated statutory activity.", "https://www.info.gov.hk/gia/general/202506/26/P2025062600269.htm"),
        ("2025-09-30", "HKMA", "First-Window Stablecoin Issuer Application Cutoff (36 Applications)", "HKMA received 36 institutional applications during the initial window (application count, not approvals).", "https://www.hkma.gov.hk/eng/news-and-media/insight/2026/04/20260410/"),
        ("2026-04-10", "HKMA", "Grant of First Batch Stablecoin Licences: Anchorpoint (FRS01) & HSBC (FRS02)", "Two of 36 first-window applicants entered the statutory Cap. 656 register; AML analytics tools mandated.", "https://www.hkma.gov.hk/eng/regulatory-resources/registers/register-of-licensed-stablecoin-issuers/"),
        ("2026-06", "FSTB / SFC / LegCo", "Completion of Two Public Consultations & LegCo FA Panel Briefing", "Government & SFC briefed LegCo Panel on Financial Affairs on expanding Cap. 615 VA service categories.", "https://www.info.gov.hk/gia/general/202612/02/P2026120200402.htm"),
        ("2026-10-16", "SFC", "SFC Licensed VATP Register Snapshot (13 Formally Licensed Platforms)", "Official Last-Update stamp on SFC VATP list; verified unchanged during 2026-12-02 audit check.", "https://www.sfc.hk/en/Welcome-to-the-Fintech-Contact-Point/Virtual-assets/Virtual-asset-trading-platforms-operators/Lists-of-virtual-asset-trading-platforms"),
        ("2026-10-23", "HSBC (Corporate)", "Commercial Launch of HSBC RedCoin (FRS02) on PayMe by HSBC", "First commercial rollout announcement by a licensed Cap. 656 issuer (private DLT closed-loop rail).", "https://www.about.hsbc.com.hk/news-and-media/hsbc-redcoin-launches-today"),
        ("2026-10-26", "SFC / LegCo LCQ8", "SFC Approval of 24/7 Secondary-Market Trading of Digital Public Funds on VATP", "Documented in Government LCQ8 written reply (2026-12-02) expanding regulated RWA distribution utility.", "https://www.info.gov.hk/gia/general/202612/02/P2026120200247.htm"),
        ("2026-11-20", "HKSAR Gazette", "Gazettal of Virtual Asset Services Legislation (Amendment) Bill 2026", "Proposed expanding Cap. 615 licensing/registration to VA dealing, advisory, management, and custody.", "https://www.info.gov.hk/gia/general/202611/20/P2026112000582.htm"),
        ("2026-11-30", "LegCo Secretariat", "Pre-Sitting Notice Scheduling First & Second Readings for 2 Dec 2026", "Scheduled 11:00 a.m. sitting notice (treated strictly as procedural schedule until post-sitting confirmation).", "https://www.info.gov.hk/gia/general/202611/30/P2026113000596.htm"),
        ("2026-12-02", "FSTB / LegCo", "Bill Submitted to LegCo & Second Reading Moved by Secretary for FSTB", "Confirmed via official Second Reading speech (P2026120200402) & LCQ8 reply; Bill debate adjourned (not yet passed).", "https://www.info.gov.hk/gia/general/202612/02/P2026120200402.htm"),
    ]
    mile_trs = []
    for dt, org, title, sig, url in milestones:
        mile_trs.append(
            f"<tr><td style='white-space:nowrap'><code>{html.escape(dt)}</code></td>"
            f"<td>{html.escape(org)}</td>"
            f"<td><strong>{html.escape(title)}</strong></td>"
            f"<td>{html.escape(sig)}</td>"
            f"<td><a href='{html.escape(url)}' target='_blank' rel='noopener'>Primary Source</a></td></tr>"
        )

    code_url = f"{REPO_WEB3}/tree/main/hk-regulatory-research"

    hero_btns = (
        f'<a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View CSV Schemas &amp; Archives</a>'
        '<a class="btn btn-secondary" href="ofac-compliance.html">F3 OFAC Screening Audit</a>'
        '<a class="btn btn-secondary" href="../index.html#index">Back to Index</a>'
    )
    kpis_html = """
        <a class="kpi-card" href="#results">
          <div class="kpi-val">13 VATPs</div>
          <div class="kpi-lbl">SFC Formally Licensed</div>
          <div class="kpi-meta">Cross-checked on Public Register</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">2 / 36</div>
          <div class="kpi-lbl">HKMA Cap. 656 Licensees</div>
          <div class="kpi-meta">FRS01 Anchorpoint · FRS02 HSBC</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">14 Events</div>
          <div class="kpi-lbl">Cap. 615 / 656 Timeline</div>
          <div class="kpi-meta">Verified through 2026-12-02</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">25 CSV Tables</div>
          <div class="kpi-lbl">Field Dictionaries &amp; Logs</div>
          <div class="kpi-meta">Zero unverified volume claims</div>
        </a>"""

    svg_html = render_svg_flow(
        "Hong Kong Regulatory Register & Timeline Audit Architecture",
        [
            ("1. PRIMARY SOURCES", "SFC / HKMA / Gazette", "VATP & FRS registers", "info.gov.hk press archive"),
            ("2. NORMALIZATION", "25 Structured CSVs", "CE Reference & dates", "Field dictionary & QA log"),
            ("3. CROSS-AUDIT", "Dual-Register Check", "SFO vs AMLO dates", "Schedule vs post-sitting"),
            ("4. VALIDATION", "Boundary Controls", "Applicants != Licensees", "SVF/FPS != VA OTC"),
            ("5. PRESENTATION", "Full Web Register", "Searchable HTML tables", "Zero static PDFs"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Compliance data question:</strong> How can compliance, business-development, and risk teams maintain an auditable, machine-readable register of Hong Kong's licensed virtual-asset operators and statutory perimeter changes without conflating applicants with licensees, SVF payment rails with OTC licences, or legislative gazettal notices with enacted law?</p>
        <p><strong>Why it matters:</strong> Public commentary frequently misstates Hong Kong's regulatory perimeter (e.g., citing 36 stablecoin applicants as "approved" or treating deemed-to-be-licensed applicants as formally licensed). Converting official SFC, HKMA, and Government Gazette filings into strict relational CSV tables eliminates ambiguity.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>SFC VATP Register (verified 2026-12-02 &amp; 2026-12-03 against SFC list updated 16 Oct 2026):</strong> Exactly <strong>13 operators</strong> hold formal SFC VATP licences — concentrated in 2024–2025 (<strong>9 of 13</strong> granted in those two years following early licensees OSL in 2020 and HashKey in 2022, plus VDX and Bixin.com in 2026). Five separate entities remain on the <em>Applicants</em> list (not formally licensed), and 1 operator (Flying Hippo / Matrixport HK) is restricted to closing-down operations through 12 Jan 2027.</li>
          <li><strong>HKMA Stablecoin Register (Cap. 656, revised 23 Apr 2026):</strong> Out of <strong>36 first-window applications</strong> closed on 30 Sep 2025, exactly <strong>2 licences</strong> took effect on 10 Apr 2026 — splitting cleanly between public Ethereum ERC-20 infrastructure (<code>FRS01</code> Anchorpoint <code>HKDAP</code>) and closed-loop bank DLT distribution (<code>FRS02</code> HSBC RedCoin).</li>
          <li><strong>Cap. 615 Statutory Expansion (verified through 2 Dec 2026):</strong> On 2 Dec 2026, the Government submitted the <em>Virtual Asset Services Legislation (Amendment) Bill 2026</em> to LegCo and moved its Second Reading (<code>P2026120200402</code>), proposing to bring four new activities — <strong>VA dealing (OTC), advisory, management, and custody</strong> — under SFC/HKMA oversight. Debate was adjourned; the Bill is <strong>not yet enacted</strong>.</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Primary registers audited:</strong>
            <ul>
              <li>SFC <em>Lists of virtual asset trading platforms</em> (last updated <code>16 Oct 2026</code>, accessed <code>2026-12-02</code>) cross-checked 1-by-1 against the SFC <em>Public Register of Licensed Persons and Registered Institutions</em> (accessed <code>2026-12-03</code>).</li>
              <li>HKMA <em>Register of Licensees under the Stablecoins Ordinance (Cap. 656)</em> (revised <code>23 Apr 2026</code>, accessed <code>2026-12-02</code>) and HKMA <em>Register of SVF Licensees</em> (<code>30 Nov 2026</code>, 10 SVF licensees + 4 issuing banks, accessed <code>2026-12-03</code>).</li>
              <li>HKSAR Government Press Releases (<code>info.gov.hk</code> archives <code>P2026112000582</code>, <code>P2026113000596</code>, <code>P2026120200247</code>, <code>P2026120200402</code>).</li>
            </ul>
          </li>
          <li><strong>Strict boundary definitions:</strong>
            <ul>
              <li><code>Formally Licensed VATP</code> vs. <code>Applicant</code>: Deemed-to-be-licensed or applicant status (bitV, Crypto.com, WhaleFin, Nebulas, Bybit) is explicitly recorded as <em>not formally licensed</em>.</li>
              <li><code>SFO vs. AMLO Dual-Date Record</code>: Early operators OSL (<code>BPJ213</code>) and HashKey (<code>BPL992</code>) carry both original SFO licence dates (2020 / 2022) and later AMLO VASP licence dates (<code>19/04/2024</code> and <code>30/05/2024</code>) on the SFC Public Register.</li>
              <li><code>Payment Rails != VA Licences</code>: HKMA Faster Payment System (FPS, operated by HKICL) and Stored Value Facility (SVF) licences govern retail fiat settlement infrastructure, distinct from VATP or proposed Cap. 615 VA dealing licences.</li>
            </ul>
          </li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Primary-source-only transcription rule:</strong> Every field in the 25 CSV tables stores verbatim dates (<code>dd/mm/yyyy</code>), CE references, source URLs, last-updated stamps, and explicit quality boundaries — refusing to extrapolate trading volumes, user counts, or market shares where official registers publish none.</li>
          <li><strong>Two-step legislative verification:</strong> Pre-sitting LegCo agenda notices (e.g., 30 Nov 2026 notice for 2 Dec sitting) are logged strictly as scheduled timetables and never upgraded to completed legislative actions until post-sitting official speeches or Hansard records are verified.</li>
          <li><strong>Rejected alternatives:</strong> Removed static PDF digest exports from the website in favor of full-text HTML tables and raw CSV files so every CE reference and press-release ID is directly searchable and diffable in Git.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results — Complete Web Registers &amp; Statutory Timeline</h2>

        <h3>6.1 Licensing Wave &amp; Statutory Perimeter Overview</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Nine of Hong Kong's 13 formal VATP licences were granted during the 2024–2025 licensing wave, while Cap. 656 stablecoin approvals remain highly selective (2 licensees approved out of 36 first-window applicants).</div>
        <figure>
          <img src="../assets/reg/fig1_hk_licensing_perimeter.png" alt="Left chart shows SFC formal VATP licences granted by year totaling 13; right chart compares 13 licensed VATPs, 5 unlicensed applicants, 1 closing-down operator, and 2 HKMA stablecoin licensees" loading="lazy" />
          <figcaption>Source: SFC VATP Lists (updated 16 Oct 2026) and HKMA Cap. 656 Register (revised 23 Apr 2026), audited 2026-12-02.</figcaption>
        </figure>

        <h3>6.2 All 13 SFC Formally Licensed Virtual Asset Trading Platforms</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>CE Ref</th><th>Platform</th><th>Licensed Legal Entity</th><th class="num">Formal Licence Date</th><th>Status</th><th>Primary Register</th></tr>
            </thead>
            <tbody>{''.join(vatp_trs)}</tbody>
          </table>
        </div>

        <h3>6.3 HKMA Licensed Stablecoin Issuers (Cap. 656 Register)</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Licence</th><th>Licensed Issuer</th><th class="num">Effective Date</th><th>Issuance &amp; Distribution Architecture</th><th>Primary Register</th></tr>
            </thead>
            <tbody>{''.join(frs_trs)}</tbody>
          </table>
        </div>

        <h3>6.4 Hong Kong Virtual Asset Statutory &amp; Regulatory Timeline (14 Verified Milestones)</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Date</th><th>Authority</th><th>Milestone</th><th>Compliance &amp; Market Structure Implication</th><th>Source</th></tr>
            </thead>
            <tbody>{''.join(mile_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation &amp; Audit Controls</h2>
        <ul>
          <li><strong>13 / 13 SFC Public Register cross-check:</strong> Verified every CE reference (<code>BPJ213</code> through <code>BUY737</code>) against individual SFC Public Register entity records on 2026-12-03, confirming zero discrepancy in formal SFO licence dates and documenting dual SFO/AMLO dates in the public-register reconciliation CSV.</li>
          <li><strong>HTTP archive &amp; source-duty log:</strong> Records exact HTTP response codes, retrieval timestamps (UTC+8), and retrieval failures in dedicated source-check and local-archive CSV logs (explicitly logging 2 Dec 2026 LegCo agenda TLS/504 timeouts rather than guessing unverified Bill Committee details).</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Point-in-time snapshot (`2026-12-02` / `2026-12-03`):</strong> Licensing lists and pending LegCo bills evolve continuously; applicants (`Crypto.com`, `Bybit`, `bitV`, `Nebulas`) or closing-down deadlines (`12 Jan 2027` for Flying Hippo) require re-polling before operational reliance.</li>
          <li><strong>No commercial volume or liquidity metrics:</strong> Official SFC and HKMA registers verify legal authorization only; order-book depth, retail vs. professional-investor product scope, and bank fiat-rail uptime vary widely across the 13 licensed VATPs.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>All 25 primary CSV tables, field dictionaries, and verification scripts live in <code>hk-regulatory-research/</code> and rebuild cleanly into this web page via Python 3.12:</p>
<pre><code>python3 build_portfolio.py   # compiles licensed VATP, Cap. 656 stablecoin &amp; timeline CSVs -> docs/projects/hk-regulatory-register.html</code></pre>
        <p>Expected output: Regenerates <code>docs/assets/reg/fig1_hk_licensing_perimeter.png</code> and <code>docs/projects/hk-regulatory-register.html</code> with 13 VATP rows, 2 FRS rows, and 14 timeline rows.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Data &amp; Related Audit</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">Browse All 25 Regulatory CSVs on GitHub</a>
          <a class="btn btn-secondary" href="ofac-compliance.html">Read F3 OFAC &amp; Wallet Verification Page</a>
          <a class="btn btn-secondary" href="../index.html#index">Return to Project Index</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="hk-regulatory-register.html",
        title_tag="Hong Kong Virtual Asset Regulatory Register & Cap. 615 Timeline",
        meta_desc="Complete web register of all 13 SFC-licensed VATPs, 2 HKMA Cap. 656 licensed stablecoin issuers (FRS01 Anchorpoint, FRS02 HSBC), and 14 verified Cap. 615 statutory milestones through December 2026.",
        eyebrow="Project Index · Regulatory & Market Structure Data · Personal Project",
        h1="Hong Kong Virtual Asset Regulatory Register &amp; Cap. 615 Timeline",
        lead="Audited, primary-source web register covering all 13 SFC-licensed VATPs, 2 HKMA Cap. 656 stablecoin licensees, non-licensed applicant boundaries, and 14 statutory milestones through the December 2026 Cap. 615 Amendment Bill.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=code_url,
    )


# ============================================================================
# Secondary Index 3: Due Diligence Agent — Multi-Agent Company Research App
# ============================================================================
def build_dd_agent_page() -> str:
    hero_btns = (
        f'<a class="btn btn-primary" href="{HF_DD}" target="_blank" rel="noopener">Launch Live Hugging Face Space</a>'
        f'<a class="btn btn-secondary" href="{REPO_DD}" target="_blank" rel="noopener">View Source Repository</a>'
        f'<a class="btn btn-secondary" href="{SITE_DD}" target="_blank" rel="noopener">Dedicated Architecture Site</a>'
    )
    kpis_html = """
        <a class="kpi-card" href="#methodology">
          <div class="kpi-val">5 + 3 Agents</div>
          <div class="kpi-lbl">Two-Phase Parallel Graph</div>
          <div class="kpi-meta">5 specialist + 3 peer benchmark</div>
        </a>
        <a class="kpi-card" href="#methodology">
          <div class="kpi-val">240s Guard</div>
          <div class="kpi-lbl">Per-Agent Fault Isolation</div>
          <div class="kpi-meta">Partial failure != pipeline crash</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">7 / 7 Tests</div>
          <div class="kpi-lbl">Offline Unit Test Suite</div>
          <div class="kpi-meta">Failover, timeout &amp; export checks</div>
        </a>
        <a class="kpi-card" href="#links">
          <div class="kpi-val">Live Space</div>
          <div class="kpi-lbl">Gradio 6.14 Deployment</div>
          <div class="kpi-meta">Worker thread + 5s status poll</div>
        </a>"""

    svg_html = render_svg_flow(
        "Due Diligence Multi-Agent Workflow Architecture",
        [
            ("1. QUERY & SEARCH", "Tavily -> Parallel", "AUTO provider mode", "Automatic API failover"),
            ("2. PHASE 1 (5x)", "Domain Branches", "Profile, Fin, Legal, News", "240s deadline isolation"),
            ("3. PHASE 2 (3x)", "Peer Benchmarking", "## Top 3 Competitors", "Parallel peer dossiers"),
            ("4. SYNTHESIS", "FilesystemBackend", "reports/<run-id>/ sandbox", "7/7 offline unit tests"),
            ("5. DELIVERY", "Gradio + HF Space", "5s background polling", "100-run audit trail"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Applied AI engineering question:</strong> How can multi-source corporate due diligence (corporate profile, financial health, litigation &amp; regulatory exposure, news reputation, and competitor benchmarking) be automated via LLM agents without single-provider search outages, hung agent branches, or host-filesystem path leaks?</p>
        <p><strong>Why it matters:</strong> Single-prompt LLM company summaries routinely hallucinate financial figures, disconnect over long HTTP waits, or stall indefinitely when a search API times out. Production research tools require bounded branch deadlines, search provider failover, isolated workspace paths, and deterministic offline tests.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>Two-phase parallel DeepAgents orchestration:</strong> Built a multi-agent research workflow (<code>DeepAgents 0.6.1</code> + <code>LangChain</code> + <code>DeepSeek API</code>) executing <strong>5 parallel Phase-1 research branches</strong> (<code>corporate-profile</code>, <code>financial-health</code>, <code>litigation-regulatory</code>, <code>news-reputation</code>, and <code>competitive-landscape</code>), extracting <code>## Top 3 Competitors</code> to trigger <strong>3 parallel Phase-2 peer-benchmark branches</strong>, and synthesizing bilingual workpapers.</li>
          <li><strong>Fault isolation, search failover &amp; path sandboxing:</strong> Enforces a strict <strong>240-second deadline per branch and LLM call</strong> (recording timed-out branches as explicit confidence limitations rather than crashing the run), falls back automatically from <strong>Tavily Search</strong> to <strong>Parallel Task API</strong> (<code>SEARCH_PROVIDER=auto</code>), runs jobs in a background worker thread with 5-second Gradio log polling, and isolates agent file writes inside <code>reports/&lt;run-id&gt;/</code> via a virtual <code>FilesystemBackend</code>.</li>
          <li><strong>Verified &amp; deployed:</strong> Ships with <strong>7/7 offline unit tests</strong> and runs live on Hugging Face Spaces with a 100-run indexed audit history (<code>reports/history.json</code>).</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Input / Output Schema</h2>
        <ul>
          <li><strong>Live retrieval sources:</strong> Public corporate filings, SEC 10-K/8-K disclosures, litigation/regulatory announcements, and primary news queried dynamically via Tavily Search (primary) and Parallel Task API (fallback).</li>
          <li><strong>Workspace artifact contract (<code>reports/&lt;run-id&gt;/</code>):</strong>
            <ul>
              <li><code>status.json</code> &amp; <code>run.log</code>: Real-time branch progress polled every ~5 seconds by the Gradio UI thread to prevent Hugging Face Spaces HTTP proxy disconnects.</li>
              <li>Phase-1 &amp; Phase-2 Markdown workpapers: Individual domain and competitor files mapped through virtual agent paths into the sandboxed run directory.</li>
              <li><code>reports/history.json</code>: Rolling index of the latest 100 runs with timestamps, target metadata, and downloadable report artifacts.</li>
            </ul>
          </li>
          <li><strong>Scope boundary:</strong> Operates strictly on public web sources; does not query paywalled financial terminals (Bloomberg, PitchBook, CapIQ).</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Two-phase fan-out / fan-in decomposition:</strong> Separating Phase-1 domain investigation (5 branches) from Phase-2 competitive benchmarking (3 branches triggered from Phase-1's <code>## Top 3 Competitors</code> section) grounds peer comparisons in retrieved evidence rather than zero-shot LLM recall.</li>
          <li><strong>Virtual filesystem sandboxing:</strong> Agent file operations (e.g., writing <code>/final-report.md</code>) are intercepted and rooted strictly under <code>reports/&lt;run-id&gt;/</code>, preventing cross-run collisions and arbitrary host path writes.</li>
          <li><strong>Rejected alternatives:</strong> Rejected synchronous Gradio request handlers (which dropped connections on &gt;60s Spaces proxy timeouts); rejected unbounded agent loops and single-provider search coupling.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results &amp; Operational Characteristics</h2>
        <div class="takeaway"><strong>What this tells you:</strong> Combining 240-second branch deadlines with background-thread 5-second status polling prevents both hung subagents and HTTP gateway timeouts across 8 concurrent research branches.</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>System Layer</th><th>Mechanism</th><th class="num">Bound / Cadence</th><th>Failure-Handling Behavior</th><th>Verification</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>Search Backend</strong></td><td><code>SEARCH_PROVIDER=auto</code></td><td class="num">Per tool call</td><td>Tavily Search primary &rarr; automatic Parallel Task API fallback</td><td>Offline unit test</td></tr>
              <tr><td><strong>Phase 1 Specialists</strong></td><td>5 parallel domain branches</td><td class="num">240s / branch</td><td>Timed-out branch logged as confidence limitation; run completes</td><td>Offline unit test</td></tr>
              <tr><td><strong>Phase 2 Peer Graph</strong></td><td>3 parallel competitor branches</td><td class="num">240s / branch</td><td>Triggered dynamically from <code>## Top 3 Competitors</code> heading</td><td>Competitor parser test</td></tr>
              <tr><td><strong>UI &amp; Storage</strong></td><td>Worker thread + <code>FilesystemBackend</code></td><td class="num">5s poll / 100 runs</td><td>Polls <code>status.json</code> &amp; <code>run.log</code>; isolates writes per run ID</td><td>Sandbox &amp; history tests</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation &amp; Test Coverage</h2>
        <ul>
          <li><strong>Offline deterministic unit suite (<code>tests/</code> in <code>due-diligence-agent</code> — 7/7 passing):</strong> Covers search provider auto-selection and fallback, competitor heading extraction, virtual path sandboxing inside <code>reports/&lt;run-id&gt;/</code>, timeout/error status recording, and 100-run history index management.</li>
          <li><strong>Zero-key CI compatibility:</strong> All 7 unit tests run offline without consuming DeepSeek, Tavily, or Parallel API quotas, and an archived full run (<code>examples/figma-inc-full-report.md</code>) provides deterministic regression inspection.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Public-web evidence ceiling:</strong> For early-stage private companies or stealth Web3 entities, public web search often surfaces press releases rather than audited financial statements; missing revenue/margin figures are marked unavailable rather than estimated.</li>
          <li><strong>Entity disambiguation risk:</strong> Companies sharing common names across jurisdictions can contaminate search snippets unless the user supplies a domain or jurisdiction hint in the prompt.</li>
          <li><strong>Interactive latency &amp; API cost:</strong> Full 8-agent execution consumes ~45–130 seconds and live LLM + search API credits on the hosted Hugging Face Space.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12. Offline unit tests require zero API keys; running live research locally requires an LLM API key plus <code>TAVILY_API_KEY</code> (or <code>PARALLEL_API_KEY</code>).</p>
<pre><code>git clone https://github.com/Coderplayer66/due-diligence-agent.git
cd due-diligence-agent
python3 -m unittest discover -s tests -v    # runs 7/7 offline failover, timeout &amp; export unit tests
python3 app.py                              # launches local Gradio UI (requires .env API keys for live queries)</code></pre>
        <p>Expected output: <code>Ran 7 tests ... OK</code> in offline test mode; local Gradio server on <code>http://127.0.0.1:7860</code> when launched with API credentials.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Live Demo &amp; Source Code</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{HF_DD}" target="_blank" rel="noopener">Try Live Hugging Face Space</a>
          <a class="btn btn-secondary" href="{REPO_DD}" target="_blank" rel="noopener">View GitHub Repository</a>
          <a class="btn btn-secondary" href="{SITE_DD}" target="_blank" rel="noopener">Architecture Walkthrough Site</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="due-diligence-agent.html",
        title_tag="Due Diligence Agent — Multi-Agent Company Research System",
        meta_desc="Two-phase parallel multi-agent company due diligence application (5 domain specialists + 3 competitor benchmarks) with Tavily/Parallel search failover, 240s timeout isolation, 7/7 unit tests, and live Gradio Space.",
        eyebrow="Project Index · AI Automation & Multi-Agent Engineering · Personal Project",
        h1="Due Diligence Agent — Multi-Agent Company Research System",
        lead="Fault-isolated two-phase multi-agent research workflow (5 domain specialists + 3 parallel peer benchmarks) with dual-provider search failover, 240-second per-agent guardrails, and live Hugging Face Space deployment.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=REPO_DD,
    )


# ============================================================================
# Secondary Index 4: PerpAlpha — Multi-Venue Crypto Perpetuals Research & Live Telemetry
# ============================================================================
def build_perp_alpha_page() -> str:
    evidence_url = f"{REPO_PERP}/blob/main/docs/evidence/backtest_365d_3venues.json"
    hero_btns = (
        f'<a class="btn btn-primary" href="{SITE_PERP}" target="_blank" rel="noopener">Open Live Telemetry Dashboard</a>'
        f'<a class="btn btn-secondary" href="{REPO_PERP}" target="_blank" rel="noopener">View Source Repository</a>'
        f'<a class="btn btn-secondary" href="{evidence_url}" target="_blank" rel="noopener">Inspect 365d Evidence JSON</a>'
    )
    kpis_html = """
        <a class="kpi-card" href="#results">
          <div class="kpi-val">+12.28% / 3.46</div>
          <div class="kpi-lbl">2&times; Stress CAGR / Sharpe</div>
          <div class="kpi-meta">MaxDD 2.92% vs. BTC -49.30% (365d)</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">12.35&times; / yr</div>
          <div class="kpi-lbl">CTA v4.1 Annual Turnover</div>
          <div class="kpi-meta">1.08% 2&times; cost drag · OOS Sharpe 1.96</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">1.46e-16</div>
          <div class="kpi-lbl">Zero-Lookahead Perturbation</div>
          <div class="kpi-meta">16/16 unit tests · Behavioral proof</div>
        </a>
        <a class="kpi-card" href="#architecture">
          <div class="kpi-val">Zero Open Ports</div>
          <div class="kpi-lbl">24&times;7 Live Paper Telemetry</div>
          <div class="kpi-meta">Binance / Bybit / OKX &rarr; GitHub Pages</div>
        </a>"""

    svg_html = render_svg_flow(
        "PerpAlpha Multi-Venue Quantitative Research and Live Paper Telemetry Architecture",
        [
            ("1. MARKET FEED", "3-Venue Paginated", "Binance / Bybit / OKX", "1h K-lines + Funding"),
            ("2. QUANT CORE", "60% Carry + 40% CTA", "True Ledoit-Wolf (2004)", "GP-2013 & Man AHL"),
            ("3. EXECUTION FSM", "Fail-Closed Guards", "Legging Recovery & Maker", "SQLite WAL Idempotent"),
            ("4. VERIFICATION", "2x Stress & Proof", "Perturbation 1.46e-16", "16/16 Unit Tests"),
            ("5. TELEMETRY", "GitHub Pages Push", "Zero-Port Deploy Key", "Read-Only Live Site"),
        ],
    )

    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Quantitative research &amp; systems question:</strong> Can a lightweight, strictly decoupled crypto perpetuals architecture combine cross-venue funding-rate carry (<code>Binance</code>, <code>Bybit V5</code>, <code>OKX V5</code>) with low-turnover directional CTA to survive severe bear regimes and 2&times; execution friction without lookahead leakage or monolithic UI/dependency bloat?</p>
        <p><strong>Why it matters:</strong> Naive single-venue intraday crypto CTA bots routinely collapse under turnover drag (100&times;–200&times;/yr), while pure long-only carry dries up during bear markets. Production research systems require behavioral causality proofs, analytical covariance shrinkage, crash-safe order state machines, and zero-attack-surface observability.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <ul>
          <li><strong>All-weather 60/40 dual-engine stress test (<code>2025-12-15</code> to <code>2026-12-15</code>, 15 perpetual contracts):</strong> Across a 365-day bear regime where BTC fell <strong>-49.30%</strong> (57.68% MaxDD) and the 15-coin equal-weight basket fell <strong>-51.86%</strong>, the combined 60% 3-Venue Carry + 40% Low-Turnover CTA portfolio delivered <strong>+12.28% CAGR</strong>, <strong>3.461 Sharpe</strong>, and <strong>2.92% MaxDD</strong> under 2&times; red-team slippage stress (Carry/CTA return correlation <strong>-0.006</strong>).</li>
          <li><strong>Structural turnover engineering (12&times; reduction):</strong> Upgrading from 12h rebalancing with noisy precision-matrix inversion (<code>190.5&times;/yr</code> turnover, 16.79% 2&times; fee drag) to 24h rebalancing with inverse-volatility risk parity, analytical Ledoit-Wolf portfolio vol targeting, and G&acirc;rleanu-Pedersen (2013) smoothing cut annual turnover to <strong>12.35&times;/yr</strong> (<strong>1.08%</strong> 2&times; cost drag), lifting 2&times; full-year CTA to <strong>+8.47% / 1.01 Sharpe</strong> and final 73-day OOS to <strong>+13.52% CAGR / 1.958 Sharpe / 2.07% MaxDD</strong>.</li>
          <li><strong>Zero-port live paper showcase:</strong> Runs 24&times;7 in strictly <code>PAPER</code> mode (&lt;90 MiB RAM in Docker), pushing sanitized 3-venue funding-rate matrices and soak cycles every 10 minutes to an orphan <code>gh-pages</code> branch via a repo-scoped Deploy Key — publicly verifiable at <a href="{SITE_PERP}" target="_blank" rel="noopener">coderplayer66.github.io/perp-alpha</a> with zero real-money capital at risk.</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Primary 3-venue real historical archive:</strong> 15 liquid USD-M perpetual contracts (<code>BTC</code>, <code>ETH</code>, <code>SOL</code>, <code>BNB</code>, <code>XRP</code>, <code>DOGE</code>, <code>LINK</code>, <code>AVAX</code>, <code>SUI</code>, <code>ADA</code>, <code>LTC</code>, <code>AAVE</code>, <code>APT</code>, <code>NEAR</code>, <code>UNI</code>), <code>8,761</code> hourly bars (365.04 days, <code>2025-12-15</code> to <code>2026-12-15</code>), <code>1,095</code> Binance + <code>1,095</code> Bybit + <code>~293</code> OKX real funding settlements.</li>
          <li><strong>365-day crypto calendar standardization:</strong> Every return metric, volatility target, and Bailey &amp; L&oacute;pez de Prado Deflated Sharpe Ratio (<code>DSR</code>) is calibrated strictly to <code>365</code> trading days/year (<code>8,760</code> hourly bars/year), fixing equity 252-day annualization mismatches.</li>
          <li><strong>Execution friction model (<code>MakerFillModel</code>):</strong> Incorporates square-root participation market impact, Post-Only Maker fill probability vs. Taker fallback, adverse selection penalty, and a <code>stress_multiplier = 2.0</code> red-team gate.</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Analytical Ledoit-Wolf (2004) Shrinkage (<code>cov_shrinkage.py</code>):</strong> Pure-NumPy closed-form optimal shrinkage intensity <code>&delta;*</code> computed from sample fourth moments toward the diagonal variance target (zero <code>sklearn</code> dependency, replacing hardcoded 0.35 shrinkage heuristics).</li>
          <li><strong>Low-Turnover CTA v4.1 (<code>crypto_cta_v4.py</code>):</strong> Multi-horizon medium/slow trend (1d/3d, 3d/9d, 7d/21d) passed through <strong>Man AHL (2015)</strong> non-monotonic bell response <code>z &middot; exp(-z&sup2;/4) / 0.89</code> to throttle blow-off reversals, combined with 7d volatility-adjusted cross-sectional momentum, inverse-volatility risk parity direction, Ledoit-Wolf portfolio vol targeting (22% ann. vol), and <strong>G&acirc;rleanu &amp; Pedersen (2013)</strong> dynamic cost-aware rebalancing with a 10% no-trade band.</li>
          <li><strong>3-Venue Carry &amp; Dual-Leg Execution Safety (<code>carry_executor.py</code>):</strong> Ranks cross-venue Perp-Perp funding spreads and UTA Spot-Perp carry net of friction and basis; quotes Post-Only Maker on the shallower venue first, hedges via IOC on the deeper venue, and immediately flattens unhedged delta via <code>reduceOnly</code> on failure.</li>
          <li><strong>Rejected alternatives:</strong> Rejected 12h rebalancing with unconstrained <code>&Sigma;<sup>-1</sup></code> precision-matrix inversion (caused 190.5&times;/yr turnover whipsaw); rejected exposing live HTTP ports on the VPS or embedding real-money credentials in environment files.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {svg_html}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results (365-Day Real 3-Venue Stress Benchmark)</h2>
        <div class="takeaway"><strong>What this tells you:</strong> Cutting CTA turnover from 190.5&times;/yr to 12.35&times;/yr reduced 2&times; execution cost drag from 16.79% to 1.08%, while combining 3-venue Carry with short-capable CTA produced near-zero cross-engine correlation (-0.006) during a -49.3% BTC drawdown.</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Portfolio / Benchmark (2025-12-15 to 2026-12-15)</th><th class="num">CAGR</th><th class="num">Ann. Vol</th><th class="num">Sharpe</th><th class="num">Max DD</th><th>Audit Notes</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>BTC Buy &amp; Hold</strong></td><td class="num neg">-49.30%</td><td class="num">46.49%</td><td class="num neg">-1.225</td><td class="num neg">57.68%</td><td>Bear-market benchmark</td></tr>
              <tr><td><strong>15-Coin Equal Weight</strong></td><td class="num neg">-51.86%</td><td class="num">60.05%</td><td class="num neg">-0.917</td><td class="num neg">58.62%</td><td>Broad altcoin drawdown</td></tr>
              <tr><td><strong>CTA v4.1 (2&times; Stress · Full 365d)</strong></td><td class="num pos">+8.47%</td><td class="num">8.39%</td><td class="num pos">1.010</td><td class="num">7.81%</td><td>12.35&times;/yr turnover · 1.08% 2&times; cost drag</td></tr>
              <tr><td><strong>CTA v4.1 (2&times; Stress · Final 73d OOS)</strong></td><td class="num pos">+13.52%</td><td class="num">6.59%</td><td class="num pos">1.958</td><td class="num">2.07%</td><td>Calmar 6.53 · Sortino 3.92</td></tr>
              <tr><td><strong>3-Venue Carry Model</strong></td><td class="num pos">+14.75%</td><td class="num">0.10%*</td><td class="num">&mdash;</td><td class="num">~0%*</td><td>Binance+Bybit+OKX settlements (see Limits)</td></tr>
              <tr><td><strong>Dual-Engine 60/40 Combined (2&times; Stress)</strong></td><td class="num pos"><strong>+12.28%</strong></td><td class="num"><strong>3.36%</strong></td><td class="num pos"><strong>3.461</strong></td><td class="num pos"><strong>2.92%</strong></td><td><strong>5/5 Go-Live Gates · Corr -0.006</strong></td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Anti-Lookahead Proof &amp; Test Coverage</h2>
        <ul>
          <li><strong>Behavioral zero-lookahead perturbation proof (<code>verify_zero_lookahead_perturbation</code>):</strong> Randomly shocks all prices strictly after index <code>t = 5,694</code> and asserts every portfolio weight on <code>[0, t]</code> remains numerically identical — verified at <strong><code>max_abs_diff = 1.46e-16</code></strong> (&le; <code>1e-12</code> tolerance).</li>
          <li><strong>16/16 automated unit &amp; security tests (<code>tests/</code>):</strong> Covers adaptive Ledoit-Wolf shrinkage, 365-day DSR math, SQLite WAL idempotent order transitions &amp; terminal-state locks, Carry legging-recovery <code>reduceOnly</code> flatten, <code>MakerChaser</code> repricing/fallback, naked CTA stop-order auto-repair, Bybit/OKX private WS auth/parsers, Telegram whitelist, API withdrawal-scope blocking, strict read-only dashboard <code>403</code> enforcement, and zero <code>sklearn</code>/upstream coupling.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Idealized Carry basis volatility (*):</strong> The bar-level Carry replay applies a 25% haircut to active funding and 4% idle USDT yield, but does not model intra-hour mark-to-market cross-venue basis widening; realized live Carry exhibits ~1.5%–2.5% short-term basis volatility, placing realistic combined Sharpe closer to ~1.5–2.2 rather than the idealized 3.46 bar-level figure.</li>
          <li><strong>Paper telemetry scope only:</strong> This public project runs strictly in read-only paper telemetry mode with zero real-money capital deployed; live execution requires exchange-side margin monitoring against ADL/liquidation cascades during extreme volatility.</li>
          <li><strong>Geo-restricted data endpoints:</strong> Binance FAPI (<code>451</code>) and Bybit (<code>403</code>) block restricted regions; historical downloads fall back automatically to geo-safe <code>data-api.binance.vision</code> / S3 archives when run locally.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Requires Python 3.11+ with <code>numpy</code>, <code>pandas</code>, <code>httpx</code>, <code>cryptography</code>, and <code>PyYAML</code>. Zero API keys required:</p>
<pre><code>git clone https://github.com/Coderplayer66/perp-alpha.git
cd perp-alpha
python3 -m unittest discover -s tests -v              # 16/16 unit, causality &amp; read-only security tests
python3 scripts/run_phase1_validation.py              # offline multi-regime stress smoke audit
PYTHONPATH=src python3 -m perp_alpha.dashboard.server --read-only --port 8780</code></pre>
        <p>Expected output: <code>Ran 16 tests ... OK</code>, perturbation audit <code>passed: true</code>, and local read-only dashboard on <code>http://127.0.0.1:8780</code> pre-loaded with <code>docs/evidence/backtest_365d_3venues.json</code>.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Live Telemetry Dashboard &amp; Source Code</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{SITE_PERP}" target="_blank" rel="noopener">Open Live GitHub Pages Dashboard</a>
          <a class="btn btn-secondary" href="{REPO_PERP}" target="_blank" rel="noopener">View GitHub Repository</a>
          <a class="btn btn-secondary" href="{evidence_url}" target="_blank" rel="noopener">365d Real Backtest JSON</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="perp-alpha.html",
        title_tag="PerpAlpha — Multi-Venue Crypto Perpetuals Research & Live Paper Telemetry",
        meta_desc="3-venue (Binance, Bybit V5, OKX V5) crypto perpetuals research and 24x7 read-only paper telemetry engine combining cross-venue Carry and low-turnover 24h CTA with analytical Ledoit-Wolf shrinkage, zero-lookahead proofs, and 16/16 unit tests.",
        eyebrow="Project Index · Quantitative Research & Execution Systems · Personal Project",
        h1="PerpAlpha — Multi-Venue Crypto Perpetuals Research &amp; Live Paper Telemetry",
        lead="Decoupled 3-venue (Binance / Bybit V5 / OKX V5) perpetuals research and 24&times;7 read-only paper telemetry system combining 60% cross-venue Carry with 40% low-turnover 24h CTA, analytical Ledoit-Wolf shrinkage, behavioral zero-lookahead proofs, and crash-safe SQLite WAL execution.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=REPO_PERP,
    )


def build_quant_guard_page() -> str:
    evidence_url = f"{REPO_QG}/blob/main/docs/evidence/redteam_audit_report.json"
    hero_btns = (
        f'<a class="btn btn-primary" href="{SITE_QG}" target="_blank" rel="noopener">Open Interactive Console</a>'
        f'<a class="btn btn-secondary" href="{REPO_QG}" target="_blank" rel="noopener">View Source Code (v0.3.1)</a>'
        f'<a class="btn btn-secondary" href="{evidence_url}" target="_blank" rel="noopener">23-Scenario Audit JSON</a>'
    )
    kpis_html = """
      <div class="kpi-card"><div class="kpi-label">Hermetic Unit Tests</div><div class="kpi-value">56 / 56 PASS</div><div class="kpi-note">Concurrency, TOTP, idempotency, anchors (see &sect;8 limits)</div></div>
      <div class="kpi-card"><div class="kpi-label">Self-Authored Red-Team</div><div class="kpi-value">23 / 23 PASS</div><div class="kpi-note">All 23 assert action + expected_code</div></div>
      <div class="kpi-card"><div class="kpi-label">Parity &amp; Fuzzing</div><div class="kpi-value">580 JS · 5k Fuzz</div><div class="kpi-note">Python↔JS vectors + 7 safety invariants</div></div>
      <div class="kpi-card"><div class="kpi-label">In-Process Latency</div><div class="kpi-value">0.029 / 0.088 ms</div><div class="kpi-note">Pure eval vs. SQLite WAL persisted p50</div></div>
    """
    sections = f"""
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p>Giving an LLM trading agent direct exchange API access creates non-recoverable failure modes: hallucinated 50&times; cross-margin orders, omitted stop-losses, NaN/Inf payload poisoning, salami order splitting below approval thresholds, runaway order loops, and spoofed market quotes. QuantGuard separates untrusted AI agents from execution with a fail-closed, token-authenticated pre-trade safety gateway for <strong>paper trading and exchange testnets only</strong>.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <p>QuantGuard <code>v0.3.1</code> is a zero-bloat Python safety gateway (<code>cryptography</code>, <code>httpx</code>, <code>PyYAML</code> + stdlib) enforcing <code>PRE</code> input sanitization and 8 deterministic pre-trade risk locks across Binance, Bybit V5, and OKX V5. All mutating REST calls require SHA-256 hashed Bearer tokens with role/scope separation; <code>POST /api/v1/orders</code> fetches authoritative server-side market data, enforces concurrency-serialized exposure/velocity/HITL limits, routes approved orders to a SQLite Paper ledger or allowlisted Testnet executor, and logs every decision to a keyed HMAC-SHA256 audit chain with optional Ed25519 checkpoint anchors.</p>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Scope, Security Model &amp; Verification Data</h2>
        <ul>
          <li><strong>Execution Scope:</strong> Paper ledger by default; experimental Testnet executor enforces a hardcoded URL allowlist (<code>testnet.binancefuture.com</code>, <code>api-testnet.bybit.com</code>, OKX with mandatory <code>x-simulated-trading: 1</code>) in both order placement and permission audits (<code>MAINNET_URL_REFUSED</code>; OKX permission-check simulated header remains a known gap).</li>
          <li><strong>Verification Artifacts (as of v0.3.1, Dec 2026):</strong> 56 hermetic Python unit tests (including 24-thread concurrency tests), 80 golden boundary vectors + 500 fuzz parity vectors verified in Node.js (<code>firewall_engine.js</code>), 5,000-case property fuzzing, and 23 self-authored adversarial red-team scenarios (<code>redteam_audit_report.json</code>).</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology &amp; Hardened Controls</h2>
        <ul>
          <li><strong>Identity &amp; Auth (v0.2.0 + v0.3.1):</strong> Constant-time SHA-256 Bearer token verification; <code>agent</code> tokens are rejected at startup if granted <code>decide</code> or <code>kill_clear</code>; caller-supplied <code>actor</code>/<code>approver</code> fields are ignored. STDIO MCP pins <code>--actor agent:&lt;name&gt;</code>.</li>
          <li><strong>PRE + 8-Lock Firewall:</strong> Serialized under a re-entrant lock to prevent concurrent cap bypasses. Checks NaN/Inf/future-skew (<code>PRE</code>), global kill switch &amp; per-actor quarantine with mandatory <code>reduceOnly</code> escape hatch (<code>L0</code>), gross/rolling notional &amp; daily-loss caps (<code>L1</code>), quote freshness/spread/dirty-tick (<code>L2</code>), isolated-only &le;3&times; leverage (<code>L3</code>), directional SL + fee-aware liquidation auto-stepdown (<code>L4</code>), funding bleed (<code>L5</code>), fat-finger &amp; actor/global velocity breaker (<code>L6</code>), and RFC 6238 TOTP human approval with persistent replay guard &amp; 5-fail/5-min rate limit (<code>L7</code>).</li>
          <li><strong>Audit Chain &amp; Idempotency:</strong> Externalized HMAC-SHA256 key (rejecting placeholders and &lt;32B keys) + Ed25519 signed JSONL anchors (<code>ANCHOR_VERIFIER_REQUIRED</code> fail-closed); atomic <code>(actor, client_order_id)</code> + <code>intent_hash</code> pre-reservation returning <code>409 IDEMPOTENCY_CONFLICT</code> on payload mismatch.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        <p>Untrusted AI agents submit intent-only payloads; QuantGuard owns authentication, server-side quotes, risk evaluation, TOTP approval revalidation, and Paper/Testnet execution.</p>
<pre><code>AI Agent (Bearer agent:*)
  ──▶ POST /api/v1/orders (Intent Only; no trusted quote/account/actor)
        ├── Server MarketDataProvider (2s TTL, trust_env=False, fail-closed)
        ├── Server AccountProvider (SQLite PaperLedger)
        ├── Serialized PRE + 8-Lock Firewall ──▶ ALLOW ──▶ ExecutionRouter (Paper / Testnet)
        │                                    └── HOLD  ──▶ Human TOTP ──▶ Fresh Revalidation
        └── SQLite WAL + HMAC-SHA256 Audit Chain + Optional Ed25519 Anchors</code></pre>
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Benchmark &amp; Red-Team Results</h2>
        <p><strong>What this tells you:</strong> In-process rule evaluation stays sub-millisecond even with SQLite WAL persistence (N=1,000 samples on arm64, Python 3.12.12, <code>synchronous=NORMAL</code>; excludes HTTP, auth, market-data fetch, and exchange network latency).</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Benchmark / Gate</th><th>Samples / Cases</th><th>Result</th><th>Scope &amp; Notes</th></tr></thead>
            <tbody>
              <tr><td>Pure Rule Eval (<code>record_attempt=False</code>)</td><td>1,000</td><td>p50 0.0291 ms · p99 0.0422 ms</td><td>In-process PRE + 8 locks, no DB I/O</td></tr>
              <tr><td>Persisted Eval (<code>record_attempt=True</code>)</td><td>1,000</td><td>p50 0.0884 ms · p99 0.1925 ms</td><td>Includes SQLite WAL write + SHA-256 + HMAC</td></tr>
              <tr><td>Self-Authored Red-Team Suite</td><td>23 scenarios</td><td>23 / 23 PASS</td><td>RT-01..RT-22 + 11a/11b; asserts action + code</td></tr>
              <tr><td>Python &harr; Browser JS Parity</td><td>580 vectors</td><td>580 / 580 PASS</td><td>80 golden boundary + 500 fuzz vectors in Node</td></tr>
              <tr><td>Property Fuzzing (fixed seed)</td><td>5,000 orders</td><td>7 / 7 invariants</td><td>Includes 10% NaN/Inf/garbage-type injections</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation &amp; Independent Audit Hardening (v0.3.1)</h2>
        <ul>
          <li><strong>56/56 hermetic unit tests:</strong> Covers 24-thread concurrent cap enforcement, &gt;$4,000 HITL approval rolling single-count, actor-scoped <code>409</code> idempotency conflicts, fail-closed anchor verification without verifier, TOTP 5-failure <code>429</code> lockout, forced simulation on <code>/api/v1/evaluate</code>, mainnet URL refusal, and PerpAlpha end-to-end wire compatibility.</li>
          <li><strong>PerpAlpha Sidecar Integration:</strong> Companion Fail-Closed HTTP client (<code>quant_guard_client.py</code>) routes PerpAlpha strategy intents to <code>POST /api/v1/orders</code> with token redaction and zero direct-exchange fallback by default.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Paper stops are recorded-only:</strong> <code>PaperExecutor</code> records stops in <code>paper_stop_orders</code> and provides <code>evaluate_stops()</code>, but no background polling loop auto-exits paper positions in this release.</li>
          <li><strong>Experimental Testnet execution:</strong> Single configured venue per instance; does not issue exchange-side leverage/margin configuration calls; reports fills on order acceptance rather than polling confirmed exchange fills; exposure checks read from local <code>PaperLedger</code>.</li>
          <li><strong>Ed25519 anchors require explicit key wiring:</strong> Docker Compose mounts a separate anchor volume, but signing remains disabled (<code>anchors_enabled: false</code>) until Ed25519 keys are mounted and passed via CLI flags.</li>
          <li><strong>Single-host SQLite:</strong> Designed as a local/sidecar gateway; not suitable for multi-instance horizontal scaling.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Requires Python 3.11+ (<code>cryptography</code>, <code>httpx</code>, <code>PyYAML</code>) and Node.js for JS parity. Zero API keys required:</p>
<pre><code>git clone https://github.com/Coderplayer66/QuantGuard.git
cd QuantGuard
python3 -m unittest discover -s tests -v        # 56/56 hermetic unit &amp; concurrency tests
node tests/js/run_vectors.mjs                   # 580/580 Python↔JS rule parity vectors
python3 scripts/run_redteam_benchmark.py        # 23/23 self-authored red-team scenarios</code></pre>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Interactive Console &amp; Source Code</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{SITE_QG}" target="_blank" rel="noopener">Open Interactive Security Console</a>
          <a class="btn btn-secondary" href="{REPO_QG}" target="_blank" rel="noopener">View GitHub Repository (v0.3.1)</a>
          <a class="btn btn-secondary" href="{evidence_url}" target="_blank" rel="noopener">23-Scenario Audit JSON</a>
        </div>
      </section>
"""
    return render_page_shell(
        slug="quant-guard.html",
        title_tag="QuantGuard — Token-Authenticated Fail-Closed AI Trading Safety Gateway",
        meta_desc="Token-authenticated, fail-closed pre-trade risk firewall, tiered MCP server, and Paper/Testnet execution gateway for AI trading agents (v0.3.1: 56/56 unit tests, 23/23 red-team scenarios, 580 JS parity vectors, 5k fuzz cases).",
        eyebrow="Project Index · AI Trading Safety & Execution Controls · Personal Project",
        h1="QuantGuard — Token-Authenticated AI Trading Safety Gateway (<code>v0.3.1</code>)",
        lead="Fail-closed pre-trade risk firewall, tiered JSON-RPC 2.0 MCP server, and authenticated Paper/Testnet execution gateway with serialized 8-lock enforcement, RFC 6238 TOTP human approval, and HMAC-SHA256 + Ed25519 audit anchors.",
        hero_buttons_html=hero_btns,
        kpi_cards_html=kpis_html,
        sections_html=sections,
        code_url=REPO_QG,
    )
