"""Reproducible static site builder for Zhikang Xu's Web3 / FinTech Data & Engineering Portfolio.

Generates:
  - docs/assets/style.css
  - docs/index.html                     (Homepage: Hero + 4 Flagships + Filterable Index + Method + Contact)
  - docs/projects/funding-basis.html    (F1 Standalone 10-Section Quantitative Research Page)

Usage:
    python3 build_portfolio.py
"""

from __future__ import annotations

import csv
import html
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
PROJECTS_DIR = DOCS / "projects"
ASSETS_DIR = DOCS / "assets"

QUANT_OUT = ROOT / "quant-funding-basis" / "outputs"
RWA_DATA = ROOT / "rwa-tokenomics" / "01_hk_rwa_dune_tracker" / "data"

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


SHARED_CSS = """/* Direction A: Warm editorial financial research paper — Deep Teal & Charcoal */
:root {
  --bg: #f5f4f0;
  --surface: #ffffff;
  --subtle: #f0efe9;
  --ink: #14171a;
  --muted: #374151;
  --faint: #525962;
  --accent: #0f766e;
  --accent-dark: #115e59;
  --accent-soft: #e6f4f1;
  --border: #e5e3dc;
  --border-strong: #d4d1c7;
  --amber-bg: #fdf8ec;
  --amber-border: #d97706;
  --amber-ink: #78350f;
  --pos: #166534;
  --neg: #b91c1c;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; overflow-x: clip; }
body {
  margin: 0;
  overflow-x: clip;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.62;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 4px;
}
section[id], article[id] { scroll-margin-top: 76px; }

/* Navigation */
.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: rgba(245, 244, 240, 0.94);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0.65rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}
.brand {
  font-weight: 700;
  color: var(--ink);
  font-size: 0.96rem;
  letter-spacing: -0.01em;
  white-space: nowrap;
  flex-shrink: 0;
}
.brand:hover { text-decoration: none; }
.nav-links { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem; }
.nav-link {
  color: var(--muted);
  font-size: 0.85rem;
  font-weight: 600;
  padding: 0.34rem 0.68rem;
  border-radius: 6px;
  white-space: nowrap;
  transition: background-color 0.14s, color 0.14s;
}
.nav-link:hover { background: var(--subtle); color: var(--ink); text-decoration: none; }
.nav-link.active { background: var(--accent-soft); color: var(--accent-dark); }
@media (max-width: 720px) {
  section[id], article[id] { scroll-margin-top: 98px; }
  .topbar-inner {
    flex-direction: column;
    align-items: stretch;
    padding: 0.48rem 0.9rem 0.42rem;
    gap: 0.28rem;
  }
  .brand { font-size: 0.94rem; line-height: 1.25; }
  .nav-links {
    width: 100%;
    min-width: 0;
    flex-wrap: nowrap;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
    gap: 0.2rem;
    padding: 0.05rem 0 0.1rem;
    scroll-snap-type: x proximity;
  }
  .nav-links::-webkit-scrollbar { display: none; }
  .nav-link {
    flex: 0 0 auto;
    font-size: 0.79rem;
    padding: 0.32rem 0.48rem;
    scroll-snap-align: start;
  }
  .nav-links:has(.nav-link:nth-child(5)) {
    padding-right: 1.65rem;
    -webkit-mask-image: linear-gradient(to right, #000 0%, #000 calc(100% - 28px), transparent 100%);
    mask-image: linear-gradient(to right, #000 0%, #000 calc(100% - 28px), transparent 100%);
  }
}

.wrap { max-width: 1120px; margin: 0 auto; padding: 0 1.25rem; }

/* Hero */
.hero { padding: 2.8rem 0 2.2rem; border-bottom: 1px solid var(--border); }
.eyebrow {
  display: inline-block;
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent-dark);
  background: var(--accent-soft);
  padding: 0.22rem 0.65rem;
  border-radius: 4px;
  margin-bottom: 0.85rem;
}
h1 {
  margin: 0 0 0.65rem;
  font-size: 2.15rem;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--ink);
}
.lead {
  margin: 0 0 1.1rem;
  font-size: 1.05rem;
  color: var(--muted);
  max-width: 68ch;
}
.cap-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 1.35rem; }
.cap-tag {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--ink);
  background: var(--surface);
  border: 1px solid var(--border-strong);
  padding: 0.24rem 0.7rem;
  border-radius: 4px;
}
.hero-links { display: flex; flex-wrap: wrap; gap: 0.55rem; margin-bottom: 1.5rem; }
.btn {
  display: inline-block;
  font-size: 0.86rem;
  font-weight: 600;
  padding: 0.48rem 0.95rem;
  border-radius: 6px;
  border: 1px solid transparent;
}
.btn-primary { background: var(--accent); color: #ffffff; }
.btn-primary:hover { background: var(--accent-dark); text-decoration: none; }
.btn-secondary { background: var(--surface); color: var(--ink); border-color: var(--border-strong); }
.btn-secondary:hover { background: var(--subtle); text-decoration: none; }

/* Clickable Verifiable KPI Strip */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
}
@media (max-width: 780px) { .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.kpi-card {
  display: block;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.9rem 1rem;
  color: var(--ink);
  transition: border-color 0.16s, box-shadow 0.16s, transform 0.16s;
}
.kpi-card:hover {
  border-color: var(--accent);
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
  transform: translateY(-1px);
  text-decoration: none;
}
.kpi-val {
  font-size: 1.32rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}
.kpi-lbl { font-size: 0.82rem; font-weight: 600; color: var(--muted); margin-top: 0.22rem; }
.kpi-meta { font-size: 0.78rem; color: var(--faint); margin-top: 0.2rem; font-variant-numeric: tabular-nums; }

/* Sections */
main { padding: 2rem 0 3rem; }
.section-block { margin-bottom: 2.6rem; }
.sec-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 1.1rem;
  padding-bottom: 0.55rem;
  border-bottom: 1px solid var(--border);
}
.sec-head h2 { margin: 0; font-size: 1.32rem; letter-spacing: -0.015em; }
.sec-sub { font-size: 0.86rem; color: var(--faint); }

/* Flagship Grid */
.flagship-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.15rem;
}
@media (max-width: 820px) { .flagship-grid { grid-template-columns: minmax(0, 1fr); } }
.fcard {
  background: var(--surface);
  border: 1px solid var(--border);
  border-top: 3px solid var(--accent);
  border-radius: 10px;
  padding: 1.25rem 1.35rem;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  transition: border-color 0.16s, box-shadow 0.16s, transform 0.16s;
}
.fcard:hover {
  border-color: var(--accent);
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.07);
  transform: translateY(-2px);
}
.fcard-thumb {
  display: block;
  background: #ffffff;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 0.35rem;
  margin-bottom: 0.85rem;
  overflow: hidden;
  aspect-ratio: 16 / 9;
}
.fcard-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}
.fcard-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.45rem;
}
.fcard-id {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.76rem;
  font-weight: 700;
  color: var(--accent-dark);
  background: var(--accent-soft);
  padding: 0.15rem 0.52rem;
  border-radius: 4px;
}
.fcard-scope { font-size: 0.78rem; color: var(--faint); font-weight: 600; }
.fcard h3 { margin: 0.1rem 0 0.45rem; font-size: 1.12rem; line-height: 1.3; }
.fcard p { margin: 0 0 0.5rem; font-size: 0.88rem; color: var(--muted); }
.fcard p strong { color: var(--ink); }
.metric-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.55rem;
  margin: 0.55rem 0 0.85rem;
  padding: 0.7rem;
  background: var(--subtle);
  border-radius: 6px;
}
@media (max-width: 520px) { .metric-row { grid-template-columns: minmax(0, 1fr); } }
.mitem .mv { font-size: 0.92rem; font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; }
.mitem .ml { font-size: 0.78rem; color: var(--faint); line-height: 1.35; margin-top: 0.12rem; }
.stack-row { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-bottom: 0.95rem; }
.pill {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--muted);
  background: var(--subtle);
  border: 1px solid var(--border);
  padding: 0.16rem 0.55rem;
  border-radius: 4px;
}
.fcard-actions { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: auto; }

/* Filterable Secondary Index */
.filter-bar { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.9rem; }
.fbtn {
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--muted);
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.32rem 0.72rem;
  border-radius: 6px;
  cursor: pointer;
}
.fbtn.active { background: var(--accent); color: #ffffff; border-color: var(--accent); }
.index-list { display: flex; flex-direction: column; gap: 0.65rem; }
.index-row {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.95rem 1.15rem;
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 0.75rem;
  align-items: center;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.index-row:hover {
  border-color: var(--border-strong);
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
@media (max-width: 700px) { .index-row { grid-template-columns: minmax(0, 1fr); } }
.index-row h3 { margin: 0 0 0.25rem; font-size: 0.98rem; }
.index-row p { margin: 0 0 0.25rem; font-size: 0.85rem; color: var(--muted); }
.index-meta { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: 0.35rem; }
.index-links { display: flex; flex-wrap: wrap; gap: 0.45rem; }

/* Method & Contact Cards */
.method-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
}
@media (max-width: 820px) { .method-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 520px) { .method-grid { grid-template-columns: minmax(0, 1fr); } }
.method-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 1rem;
}
.method-card h3 { margin: 0 0 0.35rem; font-size: 0.94rem; }
.method-card p { margin: 0; font-size: 0.83rem; color: var(--muted); }

/* Standalone Project Page Layout & Sticky TOC */
.proj-layout {
  display: grid;
  grid-template-columns: 215px minmax(0, 1fr);
  gap: 1.5rem;
  align-items: start;
}
.proj-layout > main { min-width: 0; }
.toc-desktop {
  position: sticky;
  top: 76px;
  margin-top: 2rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.95rem 0.85rem;
}
.toc-title {
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--faint);
  padding: 0 0.45rem 0.45rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 0.45rem;
}
.toc-list { display: flex; flex-direction: column; gap: 0.16rem; }
.toc-link {
  display: block;
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--muted);
  padding: 0.28rem 0.5rem;
  border-radius: 5px;
  border-left: 2px solid transparent;
  transition: background-color 0.14s, color 0.14s;
}
.toc-link:hover { background: var(--subtle); color: var(--ink); text-decoration: none; }
.toc-link.active {
  background: var(--accent-soft);
  color: var(--accent-dark);
  font-weight: 600;
  border-left-color: var(--accent);
}
.toc-mobile {
  display: none;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.7rem 0.95rem;
  margin-bottom: 1.15rem;
}
.toc-mobile summary {
  font-size: 0.86rem;
  font-weight: 700;
  color: var(--ink);
  cursor: pointer;
}
.toc-mobile .toc-list { margin-top: 0.55rem; }
@media (max-width: 1020px) {
  .proj-layout { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .toc-desktop { display: none; }
  .toc-mobile { display: block; }
}

.proj-shell {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.5rem 1.65rem;
  margin-bottom: 1.35rem;
  min-width: 0;
  overflow-wrap: break-word;
}
@media (max-width: 600px) {
  .wrap { padding: 0 0.9rem; }
  .hero { padding: 2rem 0 1.75rem; }
  h1 { font-size: 1.68rem; }
  .proj-shell { padding: 1.15rem 1rem; }
  .btn { min-height: 44px; display: inline-flex; align-items: center; justify-content: center; }
}
.proj-shell h2 {
  margin: 0 0 0.85rem;
  font-size: 1.18rem;
  padding-bottom: 0.45rem;
  border-bottom: 1px solid var(--border);
  letter-spacing: -0.01em;
}
.proj-shell h3 { margin: 1.1rem 0 0.45rem; font-size: 0.98rem; color: var(--ink); }
.proj-shell p, .proj-shell li { font-size: 0.9rem; color: var(--muted); }
.proj-shell strong { color: var(--ink); }
.callout {
  background: var(--amber-bg);
  border-left: 3px solid var(--amber-border);
  padding: 0.8rem 1rem;
  border-radius: 4px;
  font-size: 0.87rem;
  color: var(--amber-ink);
  margin: 0.75rem 0;
}
.takeaway {
  background: var(--subtle);
  border-left: 3px solid var(--accent);
  padding: 0.65rem 0.9rem;
  border-radius: 4px;
  font-size: 0.87rem;
  color: var(--ink);
  margin: 0.6rem 0 0.75rem;
}
figure { margin: 0 0 1.25rem; }
figure img {
  width: 100%;
  height: auto;
  border: 1px solid var(--border);
  border-radius: 6px;
  display: block;
  cursor: zoom-in;
  transition: border-color 0.15s;
}
figure img:hover { border-color: var(--accent); }
figcaption { font-size: 0.8rem; color: var(--faint); margin-top: 0.4rem; }
figcaption::after { content: " · Click chart to enlarge."; color: var(--accent); font-weight: 500; }

/* Lightbox Dialog */
.lightbox {
  border: none;
  border-radius: 10px;
  padding: 0;
  max-width: min(94vw, 1180px);
  max-height: 92vh;
  background: var(--surface);
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.28);
}
.lightbox::backdrop { background: rgba(15, 23, 42, 0.72); backdrop-filter: blur(2px); }
.lightbox-inner { padding: 1rem 1.15rem; display: flex; flex-direction: column; gap: 0.6rem; }
.lightbox-close {
  align-self: flex-end;
  border: 1px solid var(--border-strong);
  background: var(--subtle);
  color: var(--ink);
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.3rem 0.7rem;
  border-radius: 6px;
  cursor: pointer;
}
.lightbox-close:hover { background: var(--border); }
.lightbox-inner img { max-width: 100%; max-height: 76vh; object-fit: contain; border-radius: 6px; border: 1px solid var(--border); }
.lightbox-cap { margin: 0; font-size: 0.82rem; color: var(--muted); }

/* Tables — Restrained Light Editorial Headers */
.table-wrap { max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; border: 1px solid var(--border); border-radius: 6px; margin: 0.75rem 0; }
table { width: 100%; border-collapse: collapse; font-size: 0.83rem; font-variant-numeric: tabular-nums; }
th, td { padding: 0.52rem 0.7rem; border-bottom: 1px solid var(--border); text-align: left; }
th {
  background: var(--subtle);
  color: var(--ink);
  border-bottom: 2px solid var(--border-strong);
  font-weight: 700;
  font-size: 0.78rem;
  white-space: nowrap;
}
tr:last-child td { border-bottom: none; }
tr:nth-child(even) { background: #faf9f6; }
td.num, th.num { text-align: right; }
td.pos { color: var(--pos); font-weight: 600; }
td.neg { color: var(--neg); font-weight: 600; }

.hero-links-tight { margin-bottom: 0; }
.section-note { margin-top: 0.7rem; font-size: 0.83rem; color: var(--faint); }
.contact-email { font-size: 0.86rem; color: var(--muted); }

code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  background: var(--subtle);
  padding: 0.08rem 0.32rem;
  border-radius: 4px;
  font-size: 0.84em;
  color: var(--ink);
}
pre {
  background: var(--subtle);
  color: var(--ink);
  border: 1px solid var(--border-strong);
  border-left: 3px solid var(--accent);
  padding: 0.95rem 1.05rem;
  border-radius: 6px;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  font-size: 0.82rem;
  margin: 0.5rem 0;
}
pre code { background: none; color: inherit; padding: 0; }

.contact-box {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.25rem 1.4rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
footer {
  border-top: 1px solid var(--border);
  padding: 1.4rem 0 2.4rem;
  font-size: 0.82rem;
  color: var(--faint);
  text-align: center;
}
"""


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _fmt_signed(val: str | float, suffix: str = "%") -> tuple[str, str]:
    v = float(val)
    cls = "pos" if v > 0 else ("neg" if v < 0 else "")
    sign = "+" if v > 0 else ""
    return f"{sign}{v:.2f}{suffix}", cls


def build_f1_architecture_svg() -> str:
    return """<svg viewBox="0 0 820 138" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="F1 Funding and Basis pipeline architecture">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"/>
    </marker>
  </defs>
  <rect x="1" y="1" width="818" height="136" rx="8" fill="#f5f4f0" stroke="#d4d1c7"/>

  <rect x="18" y="26" width="142" height="84" rx="6" fill="#ffffff" stroke="#d4d1c7"/>
  <text x="89" y="50" text-anchor="middle" fill="#0f766e" font-size="10" font-weight="700">1. INGESTION</text>
  <text x="89" y="69" text-anchor="middle" fill="#14171a" font-size="11" font-weight="700">Binance Vision S3</text>
  <text x="89" y="86" text-anchor="middle" fill="#374151" font-size="9.5">8h funding + 1d klines</text>
  <text x="89" y="100" text-anchor="middle" fill="#525962" font-size="9">fetch_binance_vision.py</text>

  <rect x="182" y="26" width="142" height="84" rx="6" fill="#ffffff" stroke="#d4d1c7"/>
  <text x="253" y="50" text-anchor="middle" fill="#0f766e" font-size="10" font-weight="700">2. STORAGE &amp; DQ</text>
  <text x="253" y="69" text-anchor="middle" fill="#14171a" font-size="11" font-weight="700">Aligned Daily Panel</text>
  <text x="253" y="86" text-anchor="middle" fill="#374151" font-size="9.5">6,390 rows, 0 nulls</text>
  <text x="253" y="100" text-anchor="middle" fill="#525962" font-size="9">binance_daily_panel.csv</text>

  <rect x="346" y="26" width="148" height="84" rx="6" fill="#ffffff" stroke="#0f766e" stroke-width="1.5"/>
  <text x="420" y="50" text-anchor="middle" fill="#0f766e" font-size="10" font-weight="700">3. SIGNAL &amp; RISK</text>
  <text x="420" y="69" text-anchor="middle" fill="#14171a" font-size="11" font-weight="700">Shift(1) Carry + CRI</text>
  <text x="420" y="86" text-anchor="middle" fill="#374151" font-size="9.5">Basis MTM + 24 bps RT</text>
  <text x="420" y="100" text-anchor="middle" fill="#525962" font-size="9">run_analysis.py</text>

  <rect x="516" y="26" width="136" height="84" rx="6" fill="#ffffff" stroke="#d4d1c7"/>
  <text x="584" y="50" text-anchor="middle" fill="#0f766e" font-size="10" font-weight="700">4. VALIDATION</text>
  <text x="584" y="69" text-anchor="middle" fill="#14171a" font-size="11" font-weight="700">OOS + Sensitivity</text>
  <text x="584" y="86" text-anchor="middle" fill="#374151" font-size="9.5">5 configs, 5/5 tests</text>
  <text x="584" y="100" text-anchor="middle" fill="#525962" font-size="9">test_funding_basis.py</text>

  <rect x="674" y="26" width="128" height="84" rx="6" fill="#ffffff" stroke="#d4d1c7"/>
  <text x="738" y="50" text-anchor="middle" fill="#0f766e" font-size="10" font-weight="700">5. PRESENTATION</text>
  <text x="738" y="69" text-anchor="middle" fill="#14171a" font-size="11" font-weight="700">Static Research</text>
  <text x="738" y="86" text-anchor="middle" fill="#374151" font-size="9.5">PNG charts + CSVs</text>
  <text x="738" y="100" text-anchor="middle" fill="#525962" font-size="9">GitHub Pages</text>

  <line x1="160" y1="68" x2="180" y2="68" stroke="#0f766e" stroke-width="1.5" marker-end="url(#arrow)"/>
  <line x1="324" y1="68" x2="344" y2="68" stroke="#0f766e" stroke-width="1.5" marker-end="url(#arrow)"/>
  <line x1="494" y1="68" x2="514" y2="68" stroke="#0f766e" stroke-width="1.5" marker-end="url(#arrow)"/>
  <line x1="652" y1="68" x2="672" y2="68" stroke="#0f766e" stroke-width="1.5" marker-end="url(#arrow)"/>
</svg>"""


def build_f1_page(summary: dict) -> str:
    comp_rows = _read_csv(QUANT_OUT / "strategy_comparison.csv")
    sens_rows = _read_csv(QUANT_OUT / "sensitivity_grid.csv")
    asset_rows = _read_csv(QUANT_OUT / "asset_funding_summary.csv")
    cri_rows = _read_csv(QUANT_OUT / "crowding_regime_summary.csv")

    meta = summary["metadata"]
    dq = summary["data_quality"]
    base_full = summary["base_full"]
    base_oos = summary["base_oos"]
    naive_oos = summary["naive_oos"]
    btc_oos = summary["btc_oos"]
    btc_full = summary["btc_full"]

    # Table 1: Per-asset descriptive funding & basis
    asset_trs = []
    for r in asset_rows:
        asset_trs.append(
            f"<tr><td><strong>{html.escape(r['symbol'])}</strong></td>"
            f"<td class='num'>{r['days']}</td>"
            f"<td class='num'>{float(r['mean_ann_funding_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['median_ann_funding_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['pct_days_positive_funding']):.1f}%</td>"
            f"<td class='num'>{float(r['mean_basis_bps']):.2f}</td>"
            f"<td class='num'>{float(r['p05_basis_bps']):.1f} / {float(r['p95_basis_bps']):.1f}</td></tr>"
        )

    # Table 2: Strategy vs Benchmark comparison (Full / IS / OOS)
    comp_trs = []
    for r in comp_rows:
        ann_str, ann_cls = _fmt_signed(r["ann_return_pct"])
        sh0 = float(r["sharpe_rf0"])
        sh4 = float(r["sharpe_rf4"])
        comp_trs.append(
            f"<tr><td><strong>{html.escape(r['strategy'])}</strong></td>"
            f"<td>{html.escape(r['window'])}</td>"
            f"<td class='num {ann_cls}'>{ann_str}</td>"
            f"<td class='num'>{float(r['ann_vol_pct']):.2f}%</td>"
            f"<td class='num'>{sh0:.2f}</td>"
            f"<td class='num'>{sh4:.2f}</td>"
            f"<td class='num neg'>{float(r['max_drawdown_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['ann_turnover_x']):.2f}x</td>"
            f"<td class='num'>{float(r['cost_drag_pct']):.2f}%</td></tr>"
        )

    # Table 3: Crowding Risk Monitor
    cri_trs = []
    for r in cri_rows:
        med7, c7 = _fmt_signed(r["median_fwd7_btc_pct"])
        ew7, cew = _fmt_signed(r["mean_fwd7_ew_pct"])
        cri_trs.append(
            f"<tr><td><strong>{html.escape(r['regime'])}</strong></td>"
            f"<td class='num'>{r['days']} ({float(r['share_pct']):.1f}%)</td>"
            f"<td class='num'>{float(r['avg_ann_funding_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['avg_basis_bps']):.2f} bps</td>"
            f"<td class='num {c7}'>{med7}</td>"
            f"<td class='num {cew}'>{ew7}</td>"
            f"<td class='num neg'>{float(r['median_fwd7_btc_dd_pct']):.2f}%</td>"
            f"<td class='num'><strong>{float(r['prob_5pct_drop_7d_pct']):.1f}%</strong></td></tr>"
        )

    # Table 4: 5-Config Parameter & Fee Sensitivity
    sens_trs = []
    for r in sens_rows:
        sens_trs.append(
            f"<tr><td><strong>{html.escape(r['config'])}</strong></td>"
            f"<td>{html.escape(r['label'])}</td>"
            f"<td class='num'>{float(r['is_ann_ret_pct']):+.2f}%</td>"
            f"<td class='num'>{float(r['is_sharpe_rf0']):.2f}</td>"
            f"<td class='num'>{float(r['oos_ann_ret_pct']):+.2f}%</td>"
            f"<td class='num'><strong>{float(r['oos_sharpe_rf0']):.2f}</strong></td>"
            f"<td class='num neg'>{float(r['oos_max_dd_pct']):.2f}%</td>"
            f"<td class='num'>{float(r['ann_turnover_x']):.2f}x</td>"
            f"<td class='num'>{float(r['cost_drag_pct']):.2f}%</td></tr>"
        )

    code_url = f"{REPO_WEB3}/tree/main/quant-funding-basis"
    data_url = f"{REPO_WEB3}/tree/main/quant-funding-basis/outputs"

    from portfolio_pages_extra import PROJECT_ENHANCE_JS, render_toc_items
    toc_links = render_toc_items()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>F1: Perpetual Funding Rate &amp; Basis Risk Monitor | Zhikang Xu</title>
  <meta name="description" content="Quantitative research study on 35 months of Binance USD-M perpetual funding rates, spot-futures basis, crowding drawdown risk, and cost-adjusted carry out-of-sample performance." />
  <meta property="og:title" content="F1: Perpetual Funding Rate & Basis Risk Monitor — Zhikang Xu" />
  <meta property="og:description" content="1,065 trading days, 19,170 8h funding settlements, strict shift(1) anti-lookahead backtest, 5-config sensitivity analysis, and crowding risk monitor." />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{SITE_URL}projects/funding-basis.html" />
  <meta property="og:image" content="{SITE_URL}assets/og-card.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="icon" type="image/svg+xml" href="../assets/favicon.svg" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <nav class="topbar" aria-label="Primary navigation">
    <div class="topbar-inner">
      <a class="brand" href="../index.html">Zhikang Xu</a>
      <div class="nav-links">
        <a class="nav-link" href="../index.html">Portfolio</a>
        <a class="nav-link active" href="funding-basis.html">F1 Funding &amp; Basis</a>
        <a class="nav-link" href="hk-rwa-onchain.html">F2 HK RWA</a>
        <a class="nav-link" href="ofac-compliance.html">F3 OFAC Screening</a>
        <a class="nav-link" href="industrial-vision-qc.html">F4 Vision QC</a>
        <a class="nav-link" href="../index.html#index">Index</a>
        <a class="nav-link" href="{code_url}" target="_blank" rel="noopener">View Code</a>
      </div>
    </div>
  </nav>

  <div class="wrap">
    <header class="hero">
      <div class="eyebrow">Flagship F1 · Quantitative Research · Personal Research Project</div>
      <h1>Perpetual Funding Rate &amp; Spot-Futures Basis Risk Monitor</h1>
      <p class="lead">Statistical analysis of 35 months of Binance USD-M perpetual funding and spot-futures basis across 6 major liquid contracts (2024-01-01 to 2026-11-30), pairing a cross-sectional crowding risk monitor with a cost-adjusted, anti-lookahead carry backtest.</p>
      <div class="hero-links">
        <a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View Source Code</a>
        <a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Inspect Output CSVs</a>
        <a class="btn btn-secondary" href="../index.html">Back to Portfolio</a>
      </div>
      <div class="kpi-strip">
        <a class="kpi-card" href="#data">
          <div class="kpi-val">{meta['total_8h_funding_obs']:,}</div>
          <div class="kpi-lbl">8h Funding Observations</div>
          <div class="kpi-meta">{meta['trading_days']:,} days × 6 assets · 0 nulls</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">{base_oos['ann_return_pct']:+.2f}% / {base_oos['max_drawdown_pct']:.2f}%</div>
          <div class="kpi-lbl">OOS Carry Ann. Ret / MaxDD</div>
          <div class="kpi-meta">vs BTC {btc_oos['ann_return_pct']:+.2f}% / {btc_oos['max_drawdown_pct']:.2f}%</div>
        </a>
        <a class="kpi-card" href="#results">
          <div class="kpi-val">32.3% vs 13.0%</div>
          <div class="kpi-lbl">7d &ge;5% BTC Drop Prob.</div>
          <div class="kpi-meta">Discount CRI vs Overheated CRI</div>
        </a>
        <a class="kpi-card" href="#validation">
          <div class="kpi-val">5 Configs / 5 Tests</div>
          <div class="kpi-lbl">Sensitivity &amp; Unit Tests</div>
          <div class="kpi-meta">As of {meta['date_end']} (UTC)</div>
        </a>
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
      <section class="proj-shell" id="problem">
        <h2>1. Problem</h2>
        <p><strong>Research question:</strong> Do elevated perpetual funding rates and positive spot-futures basis on major crypto contracts signal imminent spot drawdowns or harvestable delta-neutral carry — and after realistic execution fees, slippage, and mark-to-market basis moves, does a regime-filtered carry strategy outperform passive benchmarks out of sample?</p>
        <p><strong>Why it matters:</strong> Market-making, treasury, and risk teams at Hong Kong virtual asset exchanges and crypto funds routinely monitor funding and basis both as a crowding risk indicator and as a yield source. Evaluating both hypotheses under strict causal rules separates genuine structural carry from fee-eroded noise.</p>
      </section>

      <section class="proj-shell" id="summary">
        <h2>2. Executive Summary (30-Second Conclusion)</h2>
        <div class="callout"><strong>Research disclaimer:</strong> Personal quantitative research study using historical public exchange archives. It reports backtested research metrics — not live trading returns or investment advice.</div>
        <ul>
          <li><strong>Honest full-sample trade-off (2024-01-01 to 2026-11-30):</strong> On an unlevered 1.0x total-equity basis (0.50x spot + 0.50x perpetual margin, 24 bps round-trip friction), Regime-Filtered Carry earned <strong>{base_full['ann_return_pct']:+.2f}% annualized</strong> (Sharpe Rf=0: <strong>{base_full['sharpe_rf0']:.2f}</strong>, MaxDD: <strong>{base_full['max_drawdown_pct']:.2f}%</strong>, cost drag: {base_full['cost_drag_pct']:.2f}%). It <strong>trailed</strong> Always-On Equal-Weight Carry (+2.62% ann., MaxDD -0.32%) due to 0.83% switching cost drag and idle 0%-yield reserve, and <strong>trailed</strong> BTC Spot Buy-and-Hold ({btc_full['ann_return_pct']:+.2f}% ann., MaxDD {btc_full['max_drawdown_pct']:.2f}%).</li>
          <li><strong>Out-of-sample downside protection &amp; hurdle reality (2025-07-01 to 2026-11-30, 518 days):</strong> During the OOS drawdown when BTC Spot fell <strong>{btc_oos['ann_return_pct']:.2f}% annualized</strong> (MaxDD {btc_oos['max_drawdown_pct']:.2f}%) and Equal-Weight 6-Asset Spot fell -34.17%, Regime-Filtered Carry remained positive (<strong>{base_oos['ann_return_pct']:+.2f}% ann.</strong>, Sharpe Rf=0: {base_oos['sharpe_rf0']:.2f}) and cut MaxDD by 3x vs Always-On Carry (<strong>{base_oos['max_drawdown_pct']:.2f}%</strong> vs {naive_oos['max_drawdown_pct']:.2f}%). However, unlevered carry alone <strong>underperformed a 4% US Treasury risk-free hurdle</strong> (Sharpe Rf=4% &lt; 0) once funding compressed in late 2025–2026, showing why production desks pair carry collateral with yield-bearing T-bill tokens or portfolio margin.</li>
          <li><strong>Crowding Risk Monitor refutes a common retail cliché:</strong> Across 1,039 valid signal days, <strong>Discount / Stress regimes</strong> (CRI &lt; -1.5, 62 days, avg funding -2.29%) preceded a <strong>32.3% probability</strong> of a &ge;5% BTC drop within 7 days (median 7d BTC return -1.07%), whereas <strong>Overheated regimes</strong> (CRI &gt; +1.5, 69 days, avg funding +16.68%) exhibited short-term momentum persistence (+1.50% median 7d BTC return, 13.0% drop probability).</li>
        </ul>
      </section>

      <section class="proj-shell" id="data">
        <h2>3. Data &amp; Definitions</h2>
        <ul>
          <li><strong>Primary source:</strong> Binance Vision public AWS S3 historical archives (<code>data.binance.vision</code>) — USD-M Futures monthly <code>fundingRate</code> and <code>1d</code> klines paired with Spot monthly <code>1d</code> klines. Fetched UTC <code>{meta['fetched_at_utc']}</code>.</li>
          <li><strong>Sample &amp; window:</strong> Fixed 6-asset liquid universe (<code>BTC, ETH, SOL, BNB, XRP, DOGE</code>) from <strong>{meta['date_start']}</strong> through <strong>{meta['date_end']}</strong> ({meta['trading_days']:,} consecutive UTC days, {meta['total_asset_days']:,} asset-days, {meta['total_8h_funding_obs']:,} 8-hour funding settlements).</li>
          <li><strong>Exact field definitions:</strong>
            <ul>
              <li><code>funding_daily</code>: Exact sum of the 3 realized 8-hour funding rates (00:00, 08:00, 16:00 UTC) on UTC date <em>t</em>.</li>
              <li><code>annualized_funding_pct</code>: Simple annualized rate <code>funding_daily × 365 × 100</code>.</li>
              <li><code>basis_bps</code>: Daily UTC close spread <code>((perp_close - spot_close) / spot_close) × 10,000</code>.</li>
              <li><code>CRI</code> (Crowding Risk Index): <code>0.6 × z_30d(universe_funding) + 0.4 × z_30d(universe_basis)</code>, strictly trailing 30-day rolling z-scores.</li>
            </ul>
          </li>
          <li><strong>Cleaning &amp; data-quality audit:</strong> Binance Spot switched kline timestamps from milliseconds to microseconds in 2025; <code>fetch_binance_vision.py</code> normalizes all timestamps to UTC milliseconds before inner-joining spot, perpetual, and funding tables. Automated audit confirmed <strong>{dq['missing_grid_cells']} missing grid cells</strong>, <strong>{dq['duplicate_rows']} duplicates</strong>, <strong>{dq['null_values']} nulls</strong>, <strong>{dq['non_3_settlement_days']} non-3-settlement days</strong>, and <strong>{dq['basis_gt_500bps_days']} basis outliers &gt;500 bps</strong>.</li>
          <li><strong>Difference vs. external dashboards:</strong> Exchange UI APYs often compound 8h funding rates and assume 100% notional utilization or 2–5x cross-margin; this study uses simple annualization and conservative unlevered <code>0.50x</code> effective notional (50% spot + 50% perp margin = 1.0x total equity).</li>
        </ul>
      </section>

      <section class="proj-shell" id="methodology">
        <h2>4. Methodology</h2>
        <ul>
          <li><strong>Strict anti-lookahead (<code>shift(1)</code>):</strong> Portfolio weights active during UTC day <em>t</em> depend strictly on the trailing <em>L</em>-day mean annualized funding observed through UTC close <em>t-1</em>. Verified programmatically by a future-mutation invariance unit test.</li>
          <li><strong>Hysteresis entry/exit rule (Base <code>C1</code>):</strong> Enter a 1/6th slot (Long Spot + Short 1x Perp) when lagged 7-day annualized funding &ge; <code>8.0%</code>; hold until lagged 7-day funding falls below <code>2.0%</code>. Unallocated slots sit in idle USDT at 0% yield.</li>
          <li><strong>Mark-to-market basis &amp; transaction costs:</strong> Daily gross return includes realized funding plus exact basis MTM <code>-w_(t-1) × (basis_t - basis_(t-1))</code>. Turnover incurs <code>12 bps</code> one-way per notional switch (<code>24 bps</code> round-trip covering spot + perp execution and slippage). Benchmarks (BTC Spot and monthly-rebalanced 6-asset Equal-Weight Spot) incur matching 12 bps one-way spot costs on entry/rebalance.</li>
          <li><strong>Why this design (and rejected alternatives):</strong> A hysteresis band cuts churn versus a single threshold (<code>C3</code> aggressive filter incurs 2.54% cost drag vs 0.83% for <code>C1</code>). Unlevered 0.50x collateral avoids hiding liquidation tail risk behind artificial leverage; black-box ML classifiers were rejected because 1,065 daily observations across one macro cycle cannot reliably support high-dimensional non-linear fits without overfitting.</li>
        </ul>
      </section>

      <section class="proj-shell" id="architecture">
        <h2>5. Pipeline Architecture</h2>
        {build_f1_architecture_svg()}
      </section>

      <section class="proj-shell" id="results">
        <h2>6. Results</h2>

        <h3>6.1 Funding Rate Cycles &amp; Crowding Risk Regimes</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Perpetual funding compressed structurally from 15–60% annualized peaks in 2024 to mostly 0–10% across the 2025–2026 out-of-sample window, with repeated negative-funding stress episodes in late 2025 and early 2026.</div>
        <figure>
          <img src="../assets/quant/fig1_funding_basis_regimes.png" alt="Perpetual funding rates and Crowding Risk Index time series from 2024-01 to 2026-11 showing in-sample and out-of-sample split" loading="lazy" />
          <figcaption>Source: Binance Vision USD-M Futures &amp; Spot (2024-01-01 to 2026-11-30, n = 1,065 trading days). Dotted line marks Out-of-Sample start (2025-07-01).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Asset</th><th class="num">Days</th><th class="num">Mean Ann. Funding</th><th class="num">Median Ann. Funding</th><th class="num">Positive Days</th><th class="num">Mean Basis (bps)</th><th class="num">P05 / P95 Basis (bps)</th></tr>
            </thead>
            <tbody>{''.join(asset_trs)}</tbody>
          </table>
        </div>

        <h3>6.2 Strategy vs. Same-Window Benchmarks (Full, In-Sample &amp; Out-of-Sample)</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Regime-Filtered Carry avoided BTC's -52.97% out-of-sample crash and cut carry drawdown 3x versus Always-On Carry (-0.10% vs -0.32%), but switching costs and idle 0% cash caused it to trail Always-On Carry on raw return (+2.14% vs +2.62% full-period) and trail a 4% T-bill benchmark in OOS.</div>
        <figure>
          <img src="../assets/quant/fig2_equity_drawdown_oos.png" alt="Zoomed delta-neutral carry cumulative equity curves compared against BTC and 6-asset equal-weight spot underwater drawdowns" loading="lazy" />
          <figcaption>Source: run_analysis.py on Binance Vision panel (2024-01-01 to 2026-11-30). Carry assumes 0.50x effective notional (zero leverage) and 24 bps round-trip cost.</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Strategy / Benchmark</th><th>Window</th><th class="num">Ann. Return</th><th class="num">Ann. Vol</th><th class="num">Sharpe (Rf=0)</th><th class="num">Sharpe (Rf=4%)</th><th class="num">Max DD</th><th class="num">Ann. Turnover</th><th class="num">Cost Drag</th></tr>
            </thead>
            <tbody>{''.join(comp_trs)}</tbody>
          </table>
        </div>

        <h3>6.3 Crowding Regime Forward Risk &amp; Parameter Sensitivity</h3>
        <div class="takeaway"><strong>What this tells you:</strong> Left: OOS Sharpe stays positive across all 5 parameter/fee configurations (1.47 to 5.09 at Rf=0) but drops nearly in half under 40 bps retail friction. Right: Discount/Stress regimes (CRI &lt; -1.5) show 2.5x higher 7-day &ge;5% BTC crash frequency (32.3%) than Overheated regimes (13.0%).</div>
        <figure>
          <img src="../assets/quant/fig3_crowding_and_sensitivity.png" alt="Left panel shows IS vs OOS net Sharpe across 5 strategy configurations; right panel shows forward 7-day BTC drop probability by crowding regime" loading="lazy" />
          <figcaption>Source: run_analysis.py (n = 1,039 valid CRI signal days; 5 configurations evaluated identically on IS and OOS windows).</figcaption>
        </figure>

        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Crowding Regime</th><th class="num">Days (Share)</th><th class="num">Avg Funding</th><th class="num">Avg Basis</th><th class="num">Median 7d BTC</th><th class="num">Mean 7d EW Spot</th><th class="num">Median 7d BTC DD</th><th class="num">Prob(&ge;5% Drop)</th></tr>
            </thead>
            <tbody>{''.join(cri_trs)}</tbody>
          </table>
        </div>
      </section>

      <section class="proj-shell" id="validation">
        <h2>7. Validation, Sensitivity &amp; Test Coverage</h2>
        <ul>
          <li><strong>Out-of-sample discipline:</strong> In-Sample calibration window is <code>2024-01-01</code> to <code>2025-06-30</code> (547 days); Out-of-Sample evaluation window is <code>2025-07-01</code> to <code>2026-11-30</code> (518 days). Thresholds were frozen prior to OOS evaluation.</li>
          <li><strong>Parameter &amp; fee sensitivity (all 5 tested configs reported, not only the optimum):</strong></li>
        </ul>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Config</th><th>Specification</th><th class="num">IS Ann. Ret</th><th class="num">IS Sharpe</th><th class="num">OOS Ann. Ret</th><th class="num">OOS Sharpe</th><th class="num">OOS MaxDD</th><th class="num">Ann. Turn</th><th class="num">Cost Drag</th></tr>
            </thead>
            <tbody>{''.join(sens_trs)}</tbody>
          </table>
        </div>
        <ul>
          <li><strong>Automated unit tests (<code>tests/test_funding_basis.py</code> — 5/5 passing in 0.15s):</strong> (1) full panel DQ check (0 nulls/dupes/gaps); (2) strict anti-lookahead mutation test confirming future data edits after <code>2025-06-30</code> leave historical weights and returns bit-identical; (3) exact sign verification of Short-Perp basis MTM loss on +100 bps premium widening; (4) monotonic net-return degradation from 10 bps to 40 bps fees; (5) utilization bounded within <code>[0, 1]</code>.</li>
        </ul>
      </section>

      <section class="proj-shell" id="limitations">
        <h2>8. Limitations &amp; Failure Conditions</h2>
        <ul>
          <li><strong>Survivorship &amp; selection bias:</strong> Universe is fixed to 6 large-cap tokens continuously listed on Binance from 2024–2026. Including mid/small-cap perpetuals would increase both gross funding dispersion and delisting/ADL tail risk.</li>
          <li><strong>Idle collateral assumption:</strong> Unallocated slots earn 0% in this model; real institutional desks deploy idle margin into yield-bearing collateral (e.g., tokenized T-bills or exchange earn vaults) or cross-margin to clear the 4% risk-free hurdle.</li>
          <li><strong>Daily close vs. intraday liquidation risk:</strong> Basis MTM is marked on UTC daily closes. During flash crashes, intraday basis blowouts can trigger margin calls on the short perpetual leg even if end-of-day basis mean-reverts.</li>
          <li><strong>When conclusions fail:</strong> Carry turns negative during sustained bear markets with persistent negative funding; net alpha disappears completely if execution costs exceed ~40 bps round-trip (retail taker tier) or if exchange counterparty risk materializes.</li>
        </ul>
      </section>

      <section class="proj-shell" id="reproduce">
        <h2>9. Reproduction</h2>
        <p>Tested on Python 3.12 with <code>pandas&gt;=2.2</code>, <code>numpy&gt;=1.26</code>, <code>matplotlib&gt;=3.9</code>, and <code>requests&gt;=2.32</code>. No API key required.</p>
<pre><code>cd quant-funding-basis
python3 fetch_binance_vision.py --start 2024-01 --end 2026-11   # optional: refreshes data/binance_daily_panel.csv
python3 run_analysis.py                                         # regenerates outputs/*.csv, analysis_summary.json &amp; charts/*.png
python3 -m unittest discover -s tests -v                        # verifies 5/5 anti-lookahead &amp; accounting tests</code></pre>
        <p>Expected output: <code>DATA QUALITY passed=True (1065 days, 6390 asset-days, 0 missing)</code>, comparison &amp; sensitivity tables printed to stdout, 3 PNG charts saved to <code>charts/</code>, and <code>Ran 5 tests ... OK</code>.</p>
      </section>

      <section class="proj-shell" id="links">
        <h2>10. Source Code &amp; Deliverables</h2>
        <div class="hero-links hero-links-tight">
          <a class="btn btn-primary" href="{code_url}" target="_blank" rel="noopener">View Code on GitHub</a>
          <a class="btn btn-secondary" href="{data_url}" target="_blank" rel="noopener">Download Output CSVs &amp; JSON</a>
          <a class="btn btn-secondary" href="../index.html">Return to Portfolio</a>
        </div>
        <p class="section-note">Published as a reproducible static research page with downloadable CSV outputs rather than a hosted interactive server to keep hosting zero-cost and deterministic.</p>
      </section>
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


def build_homepage(quant_summary: dict, rwa_kpis: dict, rwa_rpc: dict, ofac_summary: dict) -> str:
    q_meta = quant_summary["metadata"]
    q_oos = quant_summary["base_oos"]
    btc_oos = quant_summary["btc_oos"]
    rwa_tvl_b = rwa_kpis["total_tracked_tvl_usd"] / 1e9
    rwa_date = rwa_kpis["generated_at_utc"][:10]
    hkdap_row = next(r for r in rwa_rpc["contracts"] if r["erc20_symbol"] == "HKDAP")
    hkdap_m = hkdap_row["total_supply_tokens"] / 1e6
    rpc_date = rwa_rpc["probed_at_utc"][:10]
    fn_rate = ofac_summary["overall_csv_truncation_fn_rate_pct"]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Zhikang Xu — Web3 &amp; FinTech Data Engineering, Quant Research &amp; AI Portfolio</title>
  <meta name="description" content="Evidence-backed portfolio of Zhikang Xu covering perpetual funding & basis research, Hong Kong RWA on-chain analytics, OFAC compliance screening, and real metal casting computer vision." />
  <meta property="og:title" content="Zhikang Xu — Web3 & FinTech Data & Technical Portfolio" />
  <meta property="og:description" content="Data engineering, quantitative research, on-chain analytics, and applied AI with verifiable sources, out-of-sample validation, and reproducible code." />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{SITE_URL}" />
  <meta property="og:image" content="{SITE_URL}assets/og-card.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="icon" type="image/svg+xml" href="assets/favicon.svg" />
  <link rel="stylesheet" href="assets/style.css" />
</head>
<body>
  <nav class="topbar" aria-label="Primary navigation">
    <div class="topbar-inner">
      <a class="brand" href="#">Zhikang Xu</a>
      <div class="nav-links">
        <a class="nav-link active" href="#flagships">Flagships</a>
        <a class="nav-link" href="#index">Project Index</a>
        <a class="nav-link" href="#methodology">Methodology</a>
        <a class="nav-link" href="#contact">Contact</a>
      </div>
    </div>
  </nav>

  <div class="wrap">
    <header class="hero">
      <div class="eyebrow">Hong Kong · Web3 &amp; FinTech Data / Technical Portfolio</div>
      <h1>Zhikang Xu</h1>
      <p class="lead">Hong Kong RWA, on-chain analytics, sanctions compliance, and quantitative market-structure pipelines — every figure backed by primary sources, out-of-sample tests, and reproducible code.</p>
      <div class="cap-row">
        <span class="cap-tag">On-chain &amp; Market Data</span>
        <span class="cap-tag">Quantitative Research</span>
        <span class="cap-tag">AI Automation</span>
      </div>
      <div class="hero-links">
        <a class="btn btn-primary" href="#flagships">View Flagships</a>
        <a class="btn btn-secondary" href="{GITHUB_USER}" target="_blank" rel="noopener">GitHub</a>
        <a class="btn btn-secondary" href="{LINKEDIN_URL}" target="_blank" rel="noopener">LinkedIn</a>
        <a class="btn btn-secondary" href="mailto:{EMAIL}">Email</a>
      </div>

      <div class="kpi-strip" aria-label="Verifiable portfolio evidence metrics">
        <a class="kpi-card" href="projects/funding-basis.html#data">
          <div class="kpi-val">{q_meta['total_8h_funding_obs']:,}</div>
          <div class="kpi-lbl">8h Funding Settlements</div>
          <div class="kpi-meta">Binance Vision · 2024-01–2026-11</div>
        </a>
        <a class="kpi-card" href="projects/hk-rwa-onchain.html#results">
          <div class="kpi-val">${rwa_tvl_b:.2f}B</div>
          <div class="kpi-lbl">Tracked RWA Protocol TVL</div>
          <div class="kpi-meta">DefiLlama + 6 RPC · {rwa_date}</div>
        </a>
        <a class="kpi-card" href="projects/ofac-compliance.html#results">
          <div class="kpi-val">{fn_rate:.1f}% Missed by CSV</div>
          <div class="kpi-lbl">OFAC Truncation Audit</div>
          <div class="kpi-meta">37/65 addrs lost · 2026-12-02</div>
        </a>
        <a class="kpi-card" href="projects/industrial-vision-qc.html#results">
          <div class="kpi-val">90.2% F1</div>
          <div class="kpi-lbl">Real Casting Vision AOI</div>
          <div class="kpi-meta">800 unseen castings · ~10–12 ms</div>
        </a>
      </div>
    </header>

    <main>
      <section class="section-block" id="flagships">
        <div class="sec-head">
          <h2>Flagship Projects</h2>
          <span class="sec-sub">4 selected studies across quantitative risk, on-chain RWA, compliance data, and industrial vision</span>
        </div>

        <div class="flagship-grid">
          <!-- F1 -->
          <article class="fcard" id="flagship-f1">
            <div class="fcard-top">
              <span class="fcard-id">F1 · QUANTITATIVE RESEARCH</span>
              <span class="fcard-scope">Personal Research Project</span>
            </div>
            <h3>Perpetual Funding Rate &amp; Basis Risk Monitor</h3>
            <a class="fcard-thumb" href="projects/funding-basis.html" aria-label="Preview F1 carry equity and drawdown chart">
              <img src="assets/quant/fig2_equity_drawdown_oos.png" alt="Delta-neutral carry cumulative equity curve compared against BTC spot drawdown from 2024 to 2026" loading="lazy" />
            </a>
            <p><strong>Question:</strong> Do extreme perpetual funding and basis signal crowding drawdowns or sustainable net carry?</p>
            <p><strong>Method:</strong> Anti-lookahead <code>shift(1)</code> carry backtest (24 bps RT friction) + 30d z-score Crowding Risk Index on 6 Binance contracts.</p>
            <div class="metric-row">
              <div class="mitem"><div class="mv">{q_oos['ann_return_pct']:+.2f}% / {q_oos['max_drawdown_pct']:.2f}%</div><div class="ml">OOS Ret / MaxDD (BTC {btc_oos['max_drawdown_pct']:.1f}%)</div></div>
              <div class="mitem"><div class="mv">32.3% vs 13.0%</div><div class="ml">7d &ge;5% BTC drop: Stress vs Hot</div></div>
              <div class="mitem"><div class="mv">1,065d · 5/5</div><div class="ml">2024-01–2026-11 · Unit tests</div></div>
            </div>
            <div class="stack-row">
              <span class="pill">Python</span>
              <span class="pill">Pandas / NumPy</span>
              <span class="pill">Binance Vision S3</span>
              <span class="pill">OOS + Sensitivity</span>
            </div>
            <div class="fcard-actions">
              <a class="btn btn-primary" href="projects/funding-basis.html">Read Research Page</a>
              <a class="btn btn-secondary" href="{REPO_WEB3}/tree/main/quant-funding-basis" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <!-- F2 -->
          <article class="fcard" id="flagship-f2">
            <div class="fcard-top">
              <span class="fcard-id">F2 · ON-CHAIN &amp; RWA DATA</span>
              <span class="fcard-scope">Personal Project</span>
            </div>
            <h3>Hong Kong RWA &amp; On-Chain Supply Tracker</h3>
            <a class="fcard-thumb" href="projects/hk-rwa-onchain.html" aria-label="Preview F2 RWA TVL by vertical chart">
              <img src="assets/rwa/fig1_rwa_tvl_by_vertical.png" alt="Stacked area chart of tracked RWA TVL across Private Credit, Tokenized Treasuries, and Real Estate" loading="lazy" />
            </a>
            <p><strong>Question:</strong> How do tokenized credit, Treasuries, and HKMA stablecoins reconcile across API and RPC layers?</p>
            <p><strong>Method:</strong> Exact-slug DefiLlama ETL, live Ethereum JSON-RPC probe (6 contracts incl. <code>HKDAP</code>), and 4 Trino DuneSQL templates.</p>
            <div class="metric-row">
              <div class="mitem"><div class="mv">${rwa_tvl_b:.2f}B · 4,407</div><div class="ml">TVL &amp; HHI, 6 protocols ({rwa_date})</div></div>
              <div class="mitem"><div class="mv">{hkdap_m:.2f}M HKDAP</div><div class="ml">Live ETH RPC supply ({rpc_date})</div></div>
              <div class="mitem"><div class="mv">6 / 6 Tests</div><div class="ml">Mint/Burn, dEaD &amp; ABI checks</div></div>
            </div>
            <div class="stack-row">
              <span class="pill">Python ETL</span>
              <span class="pill">DuneSQL (Trino)</span>
              <span class="pill">Ethereum JSON-RPC</span>
              <span class="pill">DefiLlama API</span>
            </div>
            <div class="fcard-actions">
              <a class="btn btn-primary" href="projects/hk-rwa-onchain.html">Read Research Page</a>
              <a class="btn btn-secondary" href="{REPO_WEB3}/tree/main/rwa-tokenomics/01_hk_rwa_dune_tracker" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <!-- F3 -->
          <article class="fcard" id="flagship-f3">
            <div class="fcard-top">
              <span class="fcard-id">F3 · COMPLIANCE &amp; SANCTIONS DATA</span>
              <span class="fcard-scope">Personal Project</span>
            </div>
            <h3>OFAC SDN Screening &amp; Multi-Chain Compliance Audit</h3>
            <a class="fcard-thumb" href="projects/ofac-compliance.html" aria-label="Preview F3 OFAC truncation and pipeline recall chart">
              <img src="assets/ofac/fig1_ofac_truncation_and_pipeline_recall.png" alt="OFAC sdn.csv 1000-character address truncation drop rates and multi-chain pipeline recall comparison" loading="lazy" />
            </a>
            <p><strong>Question:</strong> How many sanctioned wallets are silently dropped by OFAC's 1,000-char CSV feed?</p>
            <p><strong>Method:</strong> Audited <code>sdn.csv</code> vs. <code>sdn.xml</code> (19,630 records), built a Keccak-256 / Base58Check screener, and swept 5 name cutoffs.</p>
            <div class="metric-row">
              <div class="mitem"><div class="mv">37 / 65 Lost</div><div class="ml">56.9% dropped by CSV (2026-12-02)</div></div>
              <div class="mitem"><div class="mv">100% / 0 FP</div><div class="ml">XML + canonical recall (100 queries)</div></div>
              <div class="mitem"><div class="mv">67/67 · 7 Tests</div><div class="ml">ETH/BTC/TRX/USDT checksums</div></div>
            </div>
            <div class="stack-row">
              <span class="pill">Python</span>
              <span class="pill">Keccak-256 / EIP-55</span>
              <span class="pill">Base58Check</span>
              <span class="pill">OFAC XML / Fuzzy Match</span>
            </div>
            <div class="fcard-actions">
              <a class="btn btn-primary" href="projects/ofac-compliance.html">Read Research Page</a>
              <a class="btn btn-secondary" href="{REPO_WEB3}/tree/main/hk-regulatory-research/03_%E5%85%AC%E5%BC%80%E6%9D%A5%E6%BA%90%E9%92%B1%E5%8C%85%E6%A0%87%E7%AD%BE%E4%B8%8E%E8%AF%81%E6%8D%AE%E5%8C%85/tools" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <!-- F4 -->
          <article class="fcard" id="flagship-f4">
            <div class="fcard-top">
              <span class="fcard-id">F4 · COMPUTER VISION AOI</span>
              <span class="fcard-scope">Personal Project</span>
            </div>
            <h3>Industrial Vision QC — Real Metal Casting AOI</h3>
            <a class="fcard-thumb" href="projects/industrial-vision-qc.html" aria-label="Preview F4 real metal casting polar AOI pipeline">
              <img src="assets/vision/fig1_real_casting_aoi_pipeline.png" alt="Four-stage polar rotational-median defect detection strip on a real 512x512 metal pump impeller casting" loading="lazy" />
            </a>
            <p><strong>Question:</strong> Can explainable OpenCV polar metrology detect factory casting blowholes and burrs without neural weights?</p>
            <p><strong>Method:</strong> Dual-center parallax localization + polar rotational-median filtering tested across 5 configs on 800 unseen castings.</p>
            <div class="metric-row">
              <div class="mitem"><div class="mv">86.9% / 90.2%</div><div class="ml">Unseen Acc / F1 (n = 800)</div></div>
              <div class="mitem"><div class="mv">~10–12 ms</div><div class="ml">CPU latency · +13.4 pp rim lift</div></div>
              <div class="mitem"><div class="mv">5 Configs · 7/7</div><div class="ml">Sensitivity grid &amp; unit tests</div></div>
            </div>
            <div class="stack-row">
              <span class="pill">Python</span>
              <span class="pill">OpenCV</span>
              <span class="pill">NumPy / Pandas</span>
              <span class="pill">Streamlit</span>
            </div>
            <div class="fcard-actions">
              <a class="btn btn-primary" href="projects/industrial-vision-qc.html">Read Research Page</a>
              <a class="btn btn-secondary" href="{REPO_VISION}" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>
        </div>
      </section>

      <section class="section-block" id="index">
        <div class="sec-head">
          <h2>Additional Projects Index</h2>
          <span class="sec-sub">Filter by domain or live demonstration availability</span>
        </div>

        <div class="filter-bar" role="group" aria-label="Filter projects">
          <button class="fbtn active" type="button" aria-pressed="true" onclick="filterIndex('all', this)">All (5)</button>
          <button class="fbtn" type="button" aria-pressed="false" onclick="filterIndex('quant', this)">Quantitative (3)</button>
          <button class="fbtn" type="button" aria-pressed="false" onclick="filterIndex('compliance', this)">Regulatory Data (1)</button>
          <button class="fbtn" type="button" aria-pressed="false" onclick="filterIndex('ai', this)">AI &amp; Safety (2)</button>
          <button class="fbtn" type="button" aria-pressed="false" onclick="filterIndex('demo', this)">Has Live Demo (3)</button>
        </div>

        <div class="index-list">
          <article class="index-row" data-tags="quant ai python demo">
            <div>
              <h3>QuantGuard — Token-Authenticated AI Trading Safety Gateway (v0.3.1)</h3>
              <p><strong>Problem:</strong> Prevent untrusted AI trading agents from executing hallucinated leverage, missing stop-losses, NaN/Inf payloads, salami order splitting, or forged-quote trades.</p>
              <p><strong>Method:</strong> Built a fail-closed 8-lock pre-trade firewall, tiered MCP server, and authenticated Paper/Testnet execution gateway (allowlisted testnet URLs only) with serialized concurrency guards, persistent RFC 6238 TOTP rate-limited approval, HMAC-SHA256 + Ed25519 audit anchors, 56/56 unit tests, 580 Python&harr;JS parity vectors, 5k fuzz cases, and 23/23 self-authored red-team checks (0.029 ms pure / 0.088 ms persisted p50).</p>
              <div class="index-meta">
                <span class="pill">AI Trading Safety</span>
                <span class="pill">Python / SQLite WAL / Ed25519 / MCP</span>
                <span class="pill">Interactive Console</span>
              </div>
            </div>
            <div class="index-links">
              <a class="btn btn-primary" href="projects/quant-guard.html">Read Page</a>
              <a class="btn btn-secondary" href="{SITE_QG}" target="_blank" rel="noopener">Live Console</a>
              <a class="btn btn-secondary" href="{REPO_QG}" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <article class="index-row" data-tags="quant python demo">
            <div>
              <h3>PerpAlpha — Multi-Venue Crypto Perpetuals Research &amp; Live Paper Telemetry</h3>
              <p><strong>Problem:</strong> Combine cross-venue funding-rate carry with low-turnover directional CTA across Binance, Bybit V5, and OKX V5 without lookahead bias or fee-drag collapse.</p>
              <p><strong>Method:</strong> Built analytical Ledoit-Wolf (2004) shrinkage, G&acirc;rleanu-Pedersen (2013) rebalancing, Man AHL (2015) bell response, behavioral zero-lookahead proofs (1.46e-16), SQLite WAL idempotent execution, 16/16 unit tests, and a 24&times;7 read-only GitHub Pages telemetry dashboard (+12.28% CAGR / 3.46 Sharpe / 2.92% MDD under 2&times; friction vs. BTC -49.3%).</p>
              <div class="index-meta">
                <span class="pill">Quantitative Research</span>
                <span class="pill">Python / NumPy / SQLite / Docker</span>
                <span class="pill">Live Telemetry Demo</span>
              </div>
            </div>
            <div class="index-links">
              <a class="btn btn-primary" href="projects/perp-alpha.html">Read Page</a>
              <a class="btn btn-secondary" href="{SITE_PERP}" target="_blank" rel="noopener">Live Dashboard</a>
              <a class="btn btn-secondary" href="{REPO_PERP}" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <article class="index-row" data-tags="quant python">
            <div>
              <h3>TokenSim — ARB vs. ONDO Unlock Event Study &amp; Supply Model</h3>
              <p><strong>Problem:</strong> Measure whether scheduled token unlocks predict negative excess returns and model vesting overhang trajectories.</p>
              <p><strong>Method:</strong> Measured 43 real ARB unlock windows vs. ETH (-0.64% avg 7d excess return, r = -0.0797) alongside a parametric 500-path Monte Carlo simulator (5/5 unit tests).</p>
              <div class="index-meta">
                <span class="pill">Quantitative Research</span>
                <span class="pill">Python / NumPy / Streamlit</span>
                <span class="pill">Personal Project</span>
              </div>
            </div>
            <div class="index-links">
              <a class="btn btn-primary" href="projects/tokensim-unlock.html">Read Page</a>
              <a class="btn btn-secondary" href="{REPO_WEB3}/tree/main/rwa-tokenomics/03_tokensim_arbitrum" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <article class="index-row" data-tags="compliance python">
            <div>
              <h3>Hong Kong Virtual Asset Regulatory Register &amp; Cap. 615 Timeline</h3>
              <p><strong>Problem:</strong> Track SFC VATP licensing status, HKMA Cap. 656 stablecoin approvals, and Cap. 615 amendments in a machine-readable audit dataset.</p>
              <p><strong>Method:</strong> Compiled 13 SFC-licensed VATPs, 2 HKMA stablecoin licensees, and 14 regulatory milestones with primary source URLs and schema dictionaries (as of 2026-12-02).</p>
              <div class="index-meta">
                <span class="pill">Regulatory Data</span>
                <span class="pill">25 CSV Tables / Registers</span>
                <span class="pill">Personal Project</span>
              </div>
            </div>
            <div class="index-links">
              <a class="btn btn-primary" href="projects/hk-regulatory-register.html">Read Page</a>
              <a class="btn btn-secondary" href="{REPO_WEB3}/tree/main/hk-regulatory-research" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>

          <article class="index-row" data-tags="ai python demo">
            <div>
              <h3>Due Diligence Agent — Multi-Agent Company Research App</h3>
              <p><strong>Problem:</strong> Automate structured multi-source company due diligence with explicit citations, peer benchmarking, and timeout fault isolation.</p>
              <p><strong>Method:</strong> Built a 5-parallel Phase-1 + 3-peer Phase-2 DeepAgents workflow with Tavily/Parallel search fallback, 240s guardrails, 7/7 offline unit tests, and live Gradio Space.</p>
              <div class="index-meta">
                <span class="pill">AI Automation</span>
                <span class="pill">Python / DeepAgents / Gradio</span>
                <span class="pill">Live Demo</span>
              </div>
            </div>
            <div class="index-links">
              <a class="btn btn-primary" href="projects/due-diligence-agent.html">Read Page</a>
              <a class="btn btn-secondary" href="{HF_DD}" target="_blank" rel="noopener">Live Space</a>
              <a class="btn btn-secondary" href="{REPO_DD}" target="_blank" rel="noopener">View Code</a>
            </div>
          </article>
        </div>
      </section>

      <section class="section-block" id="methodology">
        <div class="sec-head">
          <h2>How I Work</h2>
          <span class="sec-sub">Evidence standards applied across every study in this portfolio</span>
        </div>
        <div class="method-grid">
          <div class="method-card">
            <h3>1. Definitions First</h3>
            <p>Every metric states its primary source, as-of timestamp, exact formula, and how it differs from external dashboards.</p>
          </div>
          <div class="method-card">
            <h3>2. Out-of-Sample Discipline</h3>
            <p>Parameters are calibrated on fixed development splits and evaluated strictly out of sample with anti-lookahead unit tests.</p>
          </div>
          <div class="method-card">
            <h3>3. Explicit Costs &amp; Limits</h3>
            <p>Execution fees, slippage, turnover drag, survivorship bias, and failure modes are reported alongside headline results — including underperformance.</p>
          </div>
          <div class="method-card">
            <h3>4. Reproducible Artifacts</h3>
            <p>Each repository ships deterministic scripts, pinned schemas, automated unit tests, and single-command local reproduction.</p>
          </div>
        </div>
      </section>

      <section class="section-block" id="contact">
        <div class="sec-head">
          <h2>Contact</h2>
          <span class="sec-sub">Direct channels for data engineering, quantitative research, and technical inquiries</span>
        </div>
        <div class="contact-box">
          <div>
            <strong>Zhikang Xu</strong><br />
            <span class="contact-email">Direct email: <a href="mailto:{EMAIL}">{EMAIL}</a></span>
          </div>
          <div class="hero-links hero-links-tight">
            <a class="btn btn-primary" href="mailto:{EMAIL}">Email</a>
            <a class="btn btn-secondary" href="{LINKEDIN_URL}" target="_blank" rel="noopener">LinkedIn</a>
            <a class="btn btn-secondary" href="{GITHUB_USER}" target="_blank" rel="noopener">GitHub</a>
          </div>
        </div>
      </section>
    </main>

    <footer>
      Zhikang Xu · Built with static semantic HTML/CSS · <a href="{REPO_WEB3}" target="_blank" rel="noopener">Portfolio Source</a>
    </footer>
  </div>

  <script>
  function filterIndex(tag, btn) {{
    document.querySelectorAll('.fbtn').forEach(b => {{
      b.classList.remove('active');
      b.setAttribute('aria-pressed', 'false');
    }});
    btn.classList.add('active');
    btn.setAttribute('aria-pressed', 'true');
    document.querySelectorAll('.index-row').forEach(row => {{
      const tags = (row.dataset.tags || '').split(' ');
      row.style.display = (tag === 'all' || tags.includes(tag)) ? '' : 'none';
    }});
  }}
  (function () {{
    const sections = Array.from(document.querySelectorAll('main section[id]'));
    const navLinks = Array.from(document.querySelectorAll('.topbar .nav-link[href^="#"]'));
    if (sections.length && navLinks.length && 'IntersectionObserver' in window) {{
      const obs = new IntersectionObserver(entries => {{
        entries.forEach(entry => {{
          if (entry.isIntersecting) {{
            const id = entry.target.id;
            navLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + id));
          }}
        }});
      }}, {{ rootMargin: '-20% 0px -65% 0px' }});
      sections.forEach(s => obs.observe(s));
    }}
  }})();
  </script>
</body>
</html>
"""


def generate_favicon_and_og(assets_dir: Path, quant_summary: dict, rwa_kpis: dict, ofac_summary: dict) -> None:
    """Generate crisp SVG favicon and 1200x630 Open Graph preview image (Direction A Warm Paper + Deep Teal)."""
    favicon_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="ZX">
  <rect width="64" height="64" rx="12" fill="#0f766e"/>
  <rect x="4" y="4" width="56" height="56" rx="9" fill="none" stroke="#e6f4f1" stroke-opacity="0.45" stroke-width="2"/>
  <text x="32" y="42" text-anchor="middle" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif" font-size="26" font-weight="800" fill="#ffffff" letter-spacing="-1">ZX</text>
</svg>
"""
    (assets_dir / "favicon.svg").write_text(favicon_svg, encoding="utf-8")

    tvl_b = rwa_kpis["total_tracked_tvl_usd"] / 1e9
    n_obs = quant_summary["metadata"]["total_8h_funding_obs"]
    fn_rate = ofac_summary["overall_csv_truncation_fn_rate_pct"]

    fig = plt.figure(figsize=(12, 6.3), dpi=100)
    fig.patch.set_facecolor("#f5f4f0")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1200)
    ax.set_ylim(0, 630)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((42, 42), 1116, 546, boxstyle="round,pad=0,rounding_size=18", facecolor="#ffffff", edgecolor="#e5e3dc", linewidth=2))
    ax.add_patch(FancyBboxPatch((42, 576), 1116, 12, boxstyle="round,pad=0,rounding_size=4", facecolor="#0f766e", edgecolor="none"))

    ax.add_patch(FancyBboxPatch((86, 486), 525, 36, boxstyle="round,pad=0,rounding_size=6", facecolor="#e6f4f1", edgecolor="none"))
    ax.text(102, 504, "HONG KONG · WEB3 & FINTECH DATA PORTFOLIO", fontsize=12.5, fontweight="bold", color="#115e59", va="center", family="DejaVu Sans")

    ax.text(86, 422, "Zhikang Xu", fontsize=44, fontweight="bold", color="#14171a", va="center", family="DejaVu Sans")
    ax.text(
        86,
        355,
        "Hong Kong RWA, on-chain analytics, sanctions compliance, and quantitative\nmarket-structure pipelines — primary data, OOS tests, reproducible code.",
        fontsize=17,
        color="#374151",
        va="center",
        linespacing=1.45,
        family="DejaVu Sans",
    )

    kpis = [
        (f"{n_obs:,}", "8h Funding Obs", "Binance Vision · 35m"),
        (f"${tvl_b:.2f}B", "RWA Protocol TVL", "DefiLlama + 6 ETH RPC"),
        (f"{fn_rate:.1f}%", "Missed by OFAC CSV", "37/65 addrs lost vs XML"),
        ("90.2% F1", "Real Casting AOI", "800 unseen · ~10-12 ms"),
    ]
    for idx, (val, lbl, sub) in enumerate(kpis):
        x0 = 86 + idx * 262
        ax.add_patch(FancyBboxPatch((x0, 118), 240, 148, boxstyle="round,pad=0,rounding_size=10", facecolor="#f5f4f0", edgecolor="#d4d1c7", linewidth=1.4))
        ax.text(x0 + 20, 224, val, fontsize=23, fontweight="bold", color="#14171a", va="center", family="DejaVu Sans")
        ax.text(x0 + 20, 180, lbl, fontsize=12.5, fontweight="bold", color="#374151", va="center", family="DejaVu Sans")
        ax.text(x0 + 20, 146, sub, fontsize=10.5, color="#525962", va="center", family="DejaVu Sans")

    ax.text(86, 74, "coderplayer66.github.io/hk-web3-portfolio", fontsize=13.5, fontweight="bold", color="#0f766e", va="center", family="DejaVu Sans")
    ax.text(1114, 74, "37/37 Unit Tests Passing", fontsize=12.5, color="#525962", ha="right", va="center", family="DejaVu Sans")

    fig.savefig(assets_dir / "og-card.png", dpi=100)
    plt.close(fig)


def main() -> None:
    from portfolio_pages_extra import (
        build_dd_agent_page,
        build_f2_page,
        build_f3_page,
        build_f4_page,
        build_perp_alpha_page,
        build_quant_guard_page,
        build_reg_register_page,
        build_tokensim_page,
    )

    DOCS.mkdir(parents=True, exist_ok=True)
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Remove any legacy PDFs from docs/ (all content migrated to native HTML pages)
    for old_pdf in DOCS.rglob("*.pdf"):
        old_pdf.unlink()

    quant_summary = json.loads((QUANT_OUT / "analysis_summary.json").read_text(encoding="utf-8"))
    rwa_kpis = json.loads((RWA_DATA / "rwa_kpis.json").read_text(encoding="utf-8"))
    rwa_rpc = json.loads((RWA_DATA / "onchain_erc20_supply.json").read_text(encoding="utf-8"))
    ofac_summary = json.loads(
        (ROOT / "hk-regulatory-research" / "03_公开来源钱包标签与证据包" / "outputs" / "screening_summary.json").read_text(
            encoding="utf-8"
        )
    )

    pages = {
        DOCS / "index.html": build_homepage(quant_summary, rwa_kpis, rwa_rpc, ofac_summary),
        PROJECTS_DIR / "funding-basis.html": build_f1_page(quant_summary),
        PROJECTS_DIR / "hk-rwa-onchain.html": build_f2_page(),
        PROJECTS_DIR / "ofac-compliance.html": build_f3_page(),
        PROJECTS_DIR / "industrial-vision-qc.html": build_f4_page(),
        PROJECTS_DIR / "tokensim-unlock.html": build_tokensim_page(),
        PROJECTS_DIR / "hk-regulatory-register.html": build_reg_register_page(),
        PROJECTS_DIR / "due-diligence-agent.html": build_dd_agent_page(),
        PROJECTS_DIR / "perp-alpha.html": build_perp_alpha_page(),
        PROJECTS_DIR / "quant-guard.html": build_quant_guard_page(),
    }

    generate_favicon_and_og(ASSETS_DIR, quant_summary, rwa_kpis, ofac_summary)
    (ASSETS_DIR / "style.css").write_text(SHARED_CSS, encoding="utf-8")
    for path, content in pages.items():
        path.write_text(content, encoding="utf-8")

    print("Built complete portfolio site:")
    print(" ", ASSETS_DIR / "favicon.svg")
    print(" ", ASSETS_DIR / "og-card.png")
    print(" ", ASSETS_DIR / "style.css")
    for path in pages:
        print(" ", path)


if __name__ == "__main__":
    main()
