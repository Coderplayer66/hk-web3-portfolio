"""Generate v9 chart and clean executive PDFs + submission_pack/."""

from __future__ import annotations

from collections import Counter
import csv
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

V9_DIR = Path(__file__).resolve().parent
P1_DIR = V9_DIR / "01_香港虚拟资产公开生态图"
P2_DIR = V9_DIR / "02_香港虚拟资产监管公开动态摘要"
SUB_DIR = V9_DIR / "submission_pack"

FONT_DIR = Path("/System/Library/Fonts/Supplemental")
if (FONT_DIR / "Arial.ttf").exists() and (FONT_DIR / "Arial Bold.ttf").exists():
    pdfmetrics.registerFont(TTFont("CleanSans", str(FONT_DIR / "Arial.ttf")))
    pdfmetrics.registerFont(TTFont("CleanSans-Bold", str(FONT_DIR / "Arial Bold.ttf")))
    pdfmetrics.registerFont(TTFont("CleanSans-Italic", str(FONT_DIR / "Arial Italic.ttf")))
    FONT_REG = "CleanSans"
    FONT_BOLD = "CleanSans-Bold"
    FONT_ITALIC = "CleanSans-Italic"
else:
    FONT_REG = "Helvetica"
    FONT_BOLD = "Helvetica-Bold"
    FONT_ITALIC = "Helvetica-Oblique"

ACCENT = colors.HexColor("#1B4332")
NAVY = colors.HexColor("#1A365D")
DARK = colors.HexColor("#1A202C")
MUTED = colors.HexColor("#4A5568")
RULE = colors.HexColor("#CBD5E0")
ROW_ALT = colors.HexColor("#F7FAFC")


def render_p1_chart(chart_path: Path) -> None:
    """Build two-panel licensing & perimeter chart directly from v9 CSV files."""
    chart_path.parent.mkdir(parents=True, exist_ok=True)
    with (P1_DIR / "csv" / "01_持牌VATP.csv").open(encoding="utf-8-sig", newline="") as f:
        vatp_rows = list(csv.DictReader(f))
    with (P1_DIR / "csv" / "02_申请人.csv").open(encoding="utf-8-sig", newline="") as f:
        app_rows = list(csv.DictReader(f))
    with (P1_DIR / "csv" / "05_稳定币持牌人.csv").open(encoding="utf-8-sig", newline="") as f:
        sc_rows = list(csv.DictReader(f))

    year_counts = Counter()
    for r in vatp_rows:
        date_str = (r.get("发牌日期（原文 dd/mm/yyyy）") or "").strip()
        year = date_str.split("/")[-1]
        year_counts[year] += 1

    years = ["2020", "2022", "2024", "2025", "2026"]
    counts = [year_counts[y] for y in years]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.2), dpi=180, gridspec_kw={"width_ratios": [1.15, 1.0]})

    bars = ax1.bar(years, counts, color=["#2b6cb0", "#2b6cb0", "#1b4332", "#2f855a", "#319795"], width=0.55)
    for b, c in zip(bars, counts):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.12, str(c), ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax1.set_ylim(0, max(counts) + 1.2)
    ax1.set_title("SFC Formal VATP Licences by Year (Total = 13)", fontsize=10, fontweight="bold", pad=8)
    ax1.set_ylabel("Licensed Operators", fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.tick_params(labelsize=8.5)

    cats = ["SFC Licensed\nVATPs", "SFC Applicants\n(Not Licensed)", "HKMA Stablecoin\nLicensees (of 36)"]
    vals = [len(vatp_rows), len(app_rows), len(sc_rows)]
    colors_bar = ["#1b4332", "#dd6b20", "#2b6cb0"]
    hbars = ax2.barh(cats[::-1], vals[::-1], color=colors_bar[::-1], height=0.5)
    for b, v in zip(hbars, vals[::-1]):
        ax2.text(b.get_width() + 0.25, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=9, fontweight="bold")
    ax2.set_xlim(0, max(vals) + 2.5)
    ax2.set_title("HK Official Register Perimeter (Dec 2026)", fontsize=10, fontweight="bold", pad=8)
    ax2.set_xlabel("Entity Count", fontsize=8.5)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.tick_params(labelsize=8.5)

    fig.tight_layout()
    fig.savefig(chart_path)
    plt.close(fig)


def build_p1_pdf(chart_path: Path, out_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=11 * mm,
        bottomMargin=10 * mm,
    )

    s_kicker = ParagraphStyle("K1", fontName=FONT_BOLD, fontSize=8.2, leading=10.5, textColor=ACCENT, spaceAfter=1.5)
    s_title = ParagraphStyle("T1", fontName=FONT_BOLD, fontSize=15, leading=18, textColor=DARK, spaceAfter=2)
    s_sub = ParagraphStyle("S1", fontName=FONT_REG, fontSize=8.0, leading=10.5, textColor=MUTED, spaceAfter=4)
    s_h2 = ParagraphStyle("H2_1", fontName=FONT_BOLD, fontSize=9.5, leading=12, textColor=ACCENT, spaceBefore=4, spaceAfter=1.8)
    s_bul = ParagraphStyle("B1", fontName=FONT_REG, fontSize=8.1, leading=10.8, textColor=DARK, leftIndent=9, firstLineIndent=-9, spaceAfter=1.6)
    s_body = ParagraphStyle("P1", fontName=FONT_REG, fontSize=8.1, leading=10.8, textColor=DARK, spaceAfter=2)
    s_src = ParagraphStyle("Src1", fontName=FONT_REG, fontSize=7.3, leading=9.8, textColor=MUTED, spaceAfter=1)

    story = [
        Paragraph("HONG KONG PUBLIC VIRTUAL-ASSET ECOSYSTEM MAP  |  v9 EXECUTIVE BRIEF", s_kicker),
        Paragraph("Licensed Perimeters, Stablecoin Issuers &amp; Payment-Rail Boundaries", s_title),
        Paragraph("Prepared by Zhikang Xu  •  SFC/HKMA Registers: 2 Dec 2026  |  SFC Public Register, FPS &amp; SVF Check: 3 Dec 2026", s_sub),
        HRFlowable(width="100%", thickness=0.8, color=ACCENT, spaceBefore=0, spaceAfter=4),
        Image(str(chart_path), width=180 * mm, height=56 * mm),
        Spacer(1, 2),
        Paragraph("Key Analytical Takeaways", s_h2),
        Paragraph("• <b>Concentrated 2024–2025 Licensing Wave:</b> 9 of 13 formally licensed SFC VATPs received licences in 2024–2025 (plus 2 in 2026: VDX, Bixin.com), following pioneers OSL (2020) and HashKey (2022).", s_bul),
        Paragraph("• <b>SFO vs. AMLO Dual-Date Audit:</b> Public Register checks across all 13 operators match list SFO dates; OSL (BPJ213) and HashKey (BPL992) also carry later AMLO VASP licence dates (19/04/2024 and 30/05/2024).", s_bul),
        Paragraph("• <b>Divergent Stablecoin Models (Cap. 656):</b> 2 of 36 first-window applicants hold licences (effective 10 Apr 2026)—Anchorpoint (FRS01, public Ethereum mainnet HKDAP) vs. HSBC (FRS02, private DLT closed-loop RedCoin).", s_bul),
        Paragraph("Official Register Summary &amp; Perimeter Boundaries", s_h2),
        Paragraph("• <b>SFC Formally Licensed VATPs (13):</b> OSL Exchange, HashKey Exchange, HKVAX, HKbitEX, Accumulus, DFX Labs, EX.IO, PantherTrade, YAX, Bullish, BGE, VDX, and Bixin.com (list updated 16 Oct 2026).", s_bul),
        Paragraph("• <b>Non-Licensed Lists:</b> 5 applicants (bitV, Crypto.com, WhaleFin, Nebulas, Bybit) are not formally licensed; deemed-to-be-licensed is not a formal licence, and WhaleFin has ceased VATP operations. Matrixport HK withdrew (12 Oct 2026) and must close down by <b>12 Jan 2027</b>.", s_bul),
        Paragraph("• <b>Payment-Rail Boundary:</b> HKMA Faster Payment System (FPS, operated by HKICL) and the SVF Register (10 SVF licensees, 4 issuing banks, 145 SVFB banks) govern retail payment infrastructure—not VATP or OTC licences.", s_bul),
        Paragraph("Scope &amp; Primary Sources", s_h2),
        Paragraph("Transcribed strictly from official registers without extrapolating unverified trading volumes or market shares. Prepared a 6-platform fiat-rail and custody check template (Table 13 CSV) for live platform disclosure audit.", s_body),
        Paragraph("Sources: SFC VATP Lists (sfc.hk/.../Lists-of-virtual-asset-trading-platforms) | SFC Public Register (sfc.hk/.../Register-of-licensed-persons-and-registered-institutions) | HKMA Stablecoin &amp; SVF Registers (hkma.gov.hk) | Anchorpoint FAQ (anchorpoint.hk/faqs/) | HSBC RedCoin (hsbc.com.hk/stablecoins/)", s_src),
    ]
    doc.build(story)


def build_p2_pdf(out_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=11 * mm,
    )

    s_kicker = ParagraphStyle("K2", fontName=FONT_BOLD, fontSize=8.3, leading=11, textColor=NAVY, spaceAfter=1.5)
    s_title = ParagraphStyle("T2", fontName=FONT_BOLD, fontSize=15.5, leading=19, textColor=DARK, spaceAfter=2)
    s_sub = ParagraphStyle("S2", fontName=FONT_REG, fontSize=8.2, leading=10.5, textColor=MUTED, spaceAfter=4)
    s_h2 = ParagraphStyle("H2_2", fontName=FONT_BOLD, fontSize=9.8, leading=12.5, textColor=NAVY, spaceBefore=5, spaceAfter=2)
    s_body = ParagraphStyle("P2", fontName=FONT_REG, fontSize=8.4, leading=11.5, textColor=DARK, spaceAfter=2.5)
    s_bul = ParagraphStyle("B2", fontName=FONT_REG, fontSize=8.3, leading=11.3, textColor=DARK, leftIndent=9, firstLineIndent=-9, spaceAfter=1.8)
    s_th = ParagraphStyle("TH2", fontName=FONT_BOLD, fontSize=8.0, leading=10.5, textColor=colors.white)
    s_td = ParagraphStyle("TD2", fontName=FONT_REG, fontSize=7.9, leading=10.6, textColor=DARK)
    s_tdb = ParagraphStyle("TDB2", fontName=FONT_BOLD, fontSize=7.9, leading=10.6, textColor=DARK)
    s_src = ParagraphStyle("Src2", fontName=FONT_REG, fontSize=7.5, leading=10, textColor=MUTED, spaceAfter=1.2)

    story = [
        Paragraph("HONG KONG VIRTUAL-ASSET REGULATORY DIGEST  |  BI-WEEKLY EDITION (v9)", s_kicker),
        Paragraph("Cap. 615 Amendment Bill: Gazette to Second Reading (20 Nov – 2 Dec 2026)", s_title),
        Paragraph("Prepared by Zhikang Xu  •  Official Publications Verified: 2 December 2026 (Asia/Shanghai, UTC+8)", s_sub),
        HRFlowable(width="100%", thickness=0.9, color=NAVY, spaceBefore=0, spaceAfter=4),
        Paragraph("Executive Headlines", s_h2),
        Paragraph("1. <b>Legislative Continuity (20 Nov → 2 Dec 2026):</b> Following Gazette publication on 20 Nov and the LegCo Secretariat notice on 30 Nov, the Government introduced the <i>Virtual Asset Services Legislation (Amendment) Bill 2026</i> on 2 Dec 2026, moving Second Reading. Passage is not yet recorded.", s_bul),
        Paragraph("2. <b>Four New Regulated VA Activities:</b> The Bill expands Cap. 615 licensing/registration to <b>dealing, advisory, management, and custody</b>, pulling standalone custodians and OTC desks into Hong Kong's statutory regime.", s_bul),
        Paragraph("3. <b>Current Registers Unchanged:</b> As of 2 Dec 2026, SFC VATP lists (updated 16 Oct 2026: 13 licensed) and the HKMA stablecoin register (revised 23 Apr 2026: FRS01 &amp; FRS02) showed no new labelled updates.", s_bul),
        Paragraph("Issue #0 (Retrospective) — 20 Nov Gazette &amp; 30 Nov LegCo Notice", s_h2),
        Paragraph(
            "<b>Fact:</b> Gazette press releases (P2026112000582 / P2026112000578) stated the Bill would be introduced for First Reading on 2 Dec. The 30 Nov LegCo Secretariat notice (P2026113000596) listed First and Second Readings for the 2 Dec sitting (11:00 a.m.), noting Second Reading debate would be adjourned. <b>Research Rule:</b> Pre-sitting notices record planned timetable only; actual introduction is verified strictly via 2 Dec post-sitting publications.",
            s_body,
        ),
        Paragraph("Issue #1 — 2 Dec 2026 Introduction, Second Reading &amp; Proposed Scope", s_h2),
        Paragraph(
            "<b>Fact:</b> On 2 Dec 2026, the Secretary's Second Reading speech (P2026120200402, 14:25 HKT) and LCQ8 reply (P2026120200247, 12:20 HKT) confirmed the Bill was submitted that day to amend AMLO (Cap. 615). VA dealing, advisory, and management broadly align with SFO Types 1, 4, and 9; VA custody focuses on safeguarding client private keys in Hong Kong. SFC sets standards and acts as front-line regulator for licensees; HKMA acts as front-line regulator for registered banks and SVFs. No commencement date is fixed. <b>Watch:</b> Direct LegCo agenda/Hansard retrieval returned 504/SSL errors; next cycle should check the Gazette legal supplement Bill text for transitional-period clauses.",
            s_body,
        ),
        Paragraph("Market Participant Business Impact Matrix", s_h2),
    ]

    matrix = [
        [
            Paragraph("Market Participant", s_th),
            Paragraph("Regulatory Shift Under Proposed Bill", s_th),
            Paragraph("Strategic &amp; Commercial Implication", s_th),
        ],
        [
            Paragraph("Licensed VATPs (13)", s_tdb),
            Paragraph("Platform licence remains active; adjacent advisory/custody boundaries clarified.", s_td),
            Paragraph("Competitive moat shifts toward institutional onboarding, banking rails &amp; tokenized fund distribution (e.g., 24/7 digital public funds noted in LCQ8).", s_td),
        ],
        [
            Paragraph("Standalone Custodians (e.g., Hex Trust)", s_tdb),
            Paragraph("<b>VA Custody</b> enters statutory SFC licensing focused on private-key safeguarding.", s_td),
            Paragraph("Formalizes regulated custody barriers (segregation, insurance, policy controls) over unregulated wallet tooling.", s_td),
        ],
        [
            Paragraph("Local OTC &amp; Dealing Desks", s_tdb),
            Paragraph("<b>VA Dealing</b> brought under Cap. 615 aligned with SFO Type 1 framework.", s_td),
            Paragraph("Accelerates market consolidation; unlicensed OTC operators face formal licensing hurdle or exit.", s_td),
        ],
        [
            Paragraph("Licensed Banks &amp; SVFs", s_tdb),
            Paragraph("Must register with SFC for VA services, with <b>HKMA as front-line regulator</b>.", s_td),
            Paragraph("Clarifies compliance path for banks offering custody partnerships, tokenized deposits, or wealth distribution.", s_td),
        ],
    ]
    t = Table(matrix, colWidths=[36 * mm, 64 * mm, 82 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("BACKGROUND", (0, 2), (-1, 2), ROW_ALT),
                ("BACKGROUND", (0, 4), (-1, 4), ROW_ALT),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 4))
    story.append(Paragraph("Primary Sources Archived Locally", s_h2))
    story.extend(
        [
            Paragraph("• Gazette Releases (20 Nov 2026): https://www.info.gov.hk/gia/general/202611/20/P2026112000582.htm (EN) | P2026112000578.htm (ZH)", s_src),
            Paragraph("• LegCo Secretariat Notice (30 Nov 2026): https://www.info.gov.hk/gia/general/202611/30/P2026113000596.htm (EN) | P2026113000593.htm (ZH)", s_src),
            Paragraph("• Second Reading Speech &amp; LCQ8 Reply (2 Dec 2026): https://www.info.gov.hk/gia/general/202612/02/P2026120200402.htm | P2026120200247.htm", s_src),
            Paragraph("• SFC VATP Lists &amp; HKMA Stablecoin Register (checked 2 Dec 2026 — unchanged)", s_src),
        ]
    )
    doc.build(story)


def build_data_check_pdf(out_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=13 * mm,
        bottomMargin=12 * mm,
    )

    s_kicker = ParagraphStyle("K3", fontName=FONT_BOLD, fontSize=8.3, leading=11, textColor=NAVY, spaceAfter=1.5)
    s_title = ParagraphStyle("T3", fontName=FONT_BOLD, fontSize=16, leading=19.5, textColor=DARK, spaceAfter=2)
    s_sub = ParagraphStyle("S3", fontName=FONT_REG, fontSize=8.2, leading=10.5, textColor=MUTED, spaceAfter=5)
    s_h2 = ParagraphStyle("H2_3", fontName=FONT_BOLD, fontSize=10, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=2.5)
    s_body = ParagraphStyle("P3", fontName=FONT_REG, fontSize=8.5, leading=11.8, textColor=DARK, spaceAfter=3)
    s_bul = ParagraphStyle("B3", fontName=FONT_REG, fontSize=8.4, leading=11.6, textColor=DARK, leftIndent=10, firstLineIndent=-10, spaceAfter=2)
    s_th = ParagraphStyle("TH3", fontName=FONT_BOLD, fontSize=8.1, leading=10.5, textColor=colors.white)
    s_td = ParagraphStyle("TD3", fontName=FONT_REG, fontSize=8.0, leading=10.8, textColor=DARK)

    story = [
        Paragraph("DATA CHECK &amp; REPRODUCIBLE VERIFICATION NOTE (v9)", s_kicker),
        Paragraph("OFAC SDN XML/CSV Audit, SFC Licence Grouping &amp; 67/67 Multi-Chain Validation", s_title),
        Paragraph("Prepared by Zhikang Xu  •  Snapshots: 2 Dec 2026 (OFAC / SFC / HKMA)  |  3 Dec 2026 (SFC Public Register &amp; Multi-Chain Check)", s_sub),
        HRFlowable(width="100%", thickness=0.9, color=NAVY, spaceBefore=0, spaceAfter=5),
        Paragraph(
            "This note documents completed, reproducible verification checks on official public files and open-source cryptographic tooling. No unverified trading volumes or synthetic market metrics are added.",
            s_body,
        ),
        Paragraph("1. Official OFAC SDN Field Counts vs. Unique Addresses (CSV Truncation Audit)", s_h2),
        Paragraph(
            "OFAC's official <i>sdn.csv</i> truncates remark fields at 1,000 characters, cutting off trailing Digital Currency Addresses (yielding 10 for Garantex and 11 for Blender.io in initial CSV parsing). The same-day official <i>sdn.xml</i> (Publish_Date 12/02/2026, Record_Count 19,630) preserves complete address fields. Reproducible via <i>tools/ofac_field_count.py</i>.",
            s_body,
        ),
    ]

    ofac_tbl = [
        [Paragraph("Entity", s_th), Paragraph("UID", s_th), Paragraph("XML Fields", s_th), Paragraph("Unique Addrs", s_th), Paragraph("Breakdown &amp; Notes", s_th)],
        [Paragraph("LAZARUS GROUP", s_td), Paragraph("27307", s_td), Paragraph("8", s_td), Paragraph("8", s_td), Paragraph("8 ETH addresses", s_td)],
        [Paragraph("GARANTEX EUROPE OU", s_td), Paragraph("36025", s_td), Paragraph("12", s_td), Paragraph("12", s_td), Paragraph("1 XBT, 7 ETH, 1 USDT, 3 TRX", s_td)],
        [Paragraph("BLENDER.IO", s_td), Paragraph("37070", s_td), Paragraph("46", s_td), Paragraph("45", s_td), Paragraph("46 XBT fields; 3F6bbvS1...QvmR listed twice (UIDs 151501 &amp; 151507)", s_td)],
    ]
    t1 = Table(ofac_tbl, colWidths=[38 * mm, 16 * mm, 21 * mm, 23 * mm, 82 * mm])
    t1.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("BACKGROUND", (0, 2), (-1, 2), ROW_ALT),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(t1)

    story.append(Paragraph("2. SFC Formal VATP Licence Dates &amp; HKMA Stablecoin Register", s_h2))
    sfc_tbl = [
        [Paragraph("Licence Year", s_th), Paragraph("Count", s_th), Paragraph("Formally Licensed Operators (SFC List Updated 16 Oct 2026)", s_th)],
        [Paragraph("2020 / 2022", s_td), Paragraph("2", s_td), Paragraph("OSL Exchange (15/12/2020); HashKey Exchange (09/11/2022)", s_td)],
        [Paragraph("2024", s_td), Paragraph("5", s_td), Paragraph("HKVAX (03/10/2024); HKbitEX, Accumulus, DFX Labs, EX.IO (18/12/2024)", s_td)],
        [Paragraph("2025", s_td), Paragraph("4", s_td), Paragraph("PantherTrade, YAX (27/01/2025); Bullish (18/02/2025); BGE (17/06/2025)", s_td)],
        [Paragraph("2026", s_td), Paragraph("2", s_td), Paragraph("VDX (13/02/2026); Bixin.com (18/05/2026)  |  Total = 13 licensed VATPs", s_td)],
    ]
    t2 = Table(sfc_tbl, colWidths=[28 * mm, 16 * mm, 136 * mm])
    t2.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("BACKGROUND", (0, 2), (-1, 2), ROW_ALT),
                ("BACKGROUND", (0, 4), (-1, 4), ROW_ALT),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(t2)
    story.append(Spacer(1, 3))
    story.append(
        Paragraph(
            "HKMA Stablecoins Ordinance (Cap. 656) Register (revised 23 Apr 2026) lists 2 licensees effective 10/04/2026: Anchorpoint Financial Limited (FRS01) and HSBC (FRS02), out of 36 first-window applications.",
            s_body,
        )
    )

    story.append(Paragraph("3. Reproducible 67/67 Multi-Chain Cryptographic Verification &amp; On-Chain Probe", s_h2))
    story.extend(
        [
            Paragraph("• <b>Full-Table Checksum Audit (67/67 Passed, 0 Failures):</b> Running <i>python3 address_check.py</i> verifies all 67 rows in the Project 3 address verification CSV (Table 07)—<b>16 ETH</b> addresses via EIP-55 Keccak-256 (1 HKDAP contract + 15 OFAC) and <b>51 non-ETH</b> addresses (47 XBT, 1 Omni USDT, 3 TRX) via double-SHA256 Base58Check version-byte validation (0x00, 0x05, 0x41).", s_bul),
            Paragraph("• <b>Live On-Chain RPC Probe (<i>onchain_contract_probe.py</i>):</b> Verified HKDAP (<i>0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA</i>) on Ethereum Mainnet at block 26,554,484 (4 Dec 2026 via publicnode): confirmed deployed bytecode (1,945 bytes), ERC-20 name <i>\"HKD At Par\"</i>, 6 decimals, and live total supply of <b>68,104,053.91 HKDAP</b> (saved in <i>hkdap_live_probe.json</i>).", s_bul),
            Paragraph("• <b>Primary Sources:</b> treasury.gov/ofac/downloads/sdn.xml &amp; sdn.csv | sfc.hk VATP Lists | hkma.gov.hk Stablecoin Register | anchorpoint.hk/faqs/", s_bul),
        ]
    )
    doc.build(story)


def main() -> None:
    chart_path = P1_DIR / "charts" / "sfc_vatp_and_stablecoin_snapshot.png"
    render_p1_chart(chart_path)

    p1_pdf = P1_DIR / "一页英文摘要.pdf"
    p2_pdf = P2_DIR / "周报_2026-12-02.pdf"
    p3_pdf = V9_DIR / "Data-Check-Note.pdf"

    build_p1_pdf(chart_path, p1_pdf)
    build_p2_pdf(p2_pdf)
    build_data_check_pdf(p3_pdf)

    SUB_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p1_pdf, SUB_DIR / "01_HK_Virtual_Asset_Ecosystem_Brief.pdf")
    shutil.copy2(p2_pdf, SUB_DIR / "02_HK_Regulatory_BiWeekly_Digest.pdf")
    shutil.copy2(p3_pdf, SUB_DIR / "03_Data_Verification_Note.pdf")
    print("Built all v9 assets and populated submission_pack/:", SUB_DIR)


if __name__ == "__main__":
    main()
