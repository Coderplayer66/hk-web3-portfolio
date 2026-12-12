"""Generate clean analytical diagrams & charts for the HK RWA Research Report."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

CHART_DIR = Path(__file__).resolve().parent.parent / "charts"


def draw_hk_rwa_stack(output_path: Path) -> None:
    """Render a clean architectural diagram of Hong Kong's Tokenized Capital Markets Stack."""
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=160)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.axis("off")

    ax.text(
        5,
        6.6,
        "Hong Kong Tokenized Capital Markets Architecture (2026-2027)",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#1a202c",
    )

    layers = [
        (
            0.5,
            4.65,
            9.0,
            1.45,
            "#ebf8ff",
            "#2b6cb0",
            "LAYER 3: ASSET & APPLICATION LAYER (SFC Oversight)",
            "• Tokenized MMFs & Green Bonds (24/7 Secondary Trading)   • Licensed VATPs (HashKey, OSL)\n"
            "• Tokenized Treasuries, Private Credit, Gold & GBA Supply-Chain Receivables",
        ),
        (
            0.5,
            2.65,
            9.0,
            1.45,
            "#f0fff4",
            "#2f855a",
            "LAYER 2: CASH & ATOMIC SETTLEMENT LAYER (HKMA Oversight)",
            "• Project Ensemble (EnsembleTX): Tokenized Deposits + 24/7 CeBM Interbank Settlement\n"
            "• Regulated Fiat-Referenced Stablecoins (FRS)   • Multi-Currency Digital Bonds & e-HKD",
        ),
        (
            0.5,
            0.65,
            9.0,
            1.45,
            "#fffaf0",
            "#c05621",
            "LAYER 1: TRUST, CUSTODY & PHYSICAL-TO-DIGITAL ORACLE LAYER",
            "• On-Chain KYC Whitelisting (ERC-3643) & AML Travel Rule Surveillance\n"
            "• Segregated Custody & SPV Bankruptcy Remoteness   • IoT / ISO-17025 Assay Attestation",
        ),
    ]

    for x, y, w, h, facecolor, edgecolor, title, body in layers:
        rect = patches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=2,
        )
        ax.add_patch(rect)
        ax.text(x + 0.25, y + h - 0.35, title, fontsize=10.5, fontweight="bold", color=edgecolor, va="center")
        ax.text(x + 0.25, y + 0.52, body, fontsize=9, color="#2d3748", va="center", linespacing=1.45)

    # Arrows between layers
    ax.annotate("", xy=(5, 4.62), xytext=(5, 4.15), arrowprops=dict(arrowstyle="<->", lw=1.8, color="#4a5568"))
    ax.text(5.18, 4.38, "Atomic DvP Settlement", fontsize=8.5, color="#4a5568", va="center", fontweight="bold")

    ax.annotate("", xy=(5, 2.62), xytext=(5, 2.15), arrowprops=dict(arrowstyle="<->", lw=1.8, color="#4a5568"))
    ax.text(5.18, 2.38, "Identity & Telemetry Attestation", fontsize=8.5, color="#4a5568", va="center", fontweight="bold")

    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def draw_rwa_tradeoff_matrix(output_path: Path) -> None:
    """Render an analytical positioning matrix of RWA verticals (Compliance vs. Secondary Liquidity)."""
    fig, ax = plt.subplots(figsize=(9.5, 5.8), dpi=160)

    verticals = [
        ("Tokenized US Treasuries\n(Permissioned: OUSG)", 9.0, 4.8, 380, "#2b6cb0"),
        ("Tokenized Treasuries\n(Transferable: USDY)", 6.5, 8.2, 420, "#3182ce"),
        ("Tokenized MMFs\n(HK SFC 24/7)", 9.2, 7.3, 340, "#2f855a"),
        ("Private Credit Pools\n(Maple / Centrifuge)", 7.4, 3.6, 280, "#805ad5"),
        ("GBA Supply-Chain\nReceivables", 8.2, 3.0, 260, "#dd6b20"),
        ("Tokenized Commodities &\nIndustrial Metals", 7.8, 5.2, 240, "#d69e2e"),
        ("Fractional Real Estate\n(Retail SPV)", 6.8, 2.1, 200, "#718096"),
    ]

    for label, comp, liq, size, color in verticals:
        ax.scatter(comp, liq, s=size, color=color, alpha=0.82, edgecolors="#1a202c", linewidth=1.2)
        offset_y = 0.42 if liq < 8.0 else -0.58
        ax.text(comp, liq + offset_y, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#2d3748")

    ax.axvline(7.5, color="#cbd5e0", linestyle="--", linewidth=1.2)
    ax.axhline(5.0, color="#cbd5e0", linestyle="--", linewidth=1.2)

    ax.set_xlim(4.8, 10.2)
    ax.set_ylim(1.0, 9.5)
    ax.set_xlabel("Regulatory & KYC Gating Rigor (Illustrative Analytical Score)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Secondary Market Liquidity & Composability", fontsize=10, fontweight="bold")
    ax.set_title(
        "RWA Vertical Positioning: Compliance Rigor vs. Secondary Liquidity (Analytical Framework)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.grid(True, linestyle=":", alpha=0.45)

    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def draw_gba_unit_economics(output_path: Path) -> None:
    """Render illustrative GBA manufacturing receivable financing comparison chart."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=160)

    # Left: Annualized All-In Financing Cost Breakdown (%)
    models = ["Traditional HK\nBank Factoring", "Tokenized Receivable Pool\n(ERC-3643 + HKMA FRS)"]
    base_rate = [7.25, 6.50]
    admin_fee = [1.80, 1.00]
    ax1.bar(models, base_rate, width=0.45, color="#2b6cb0", label="Base Yield / Interest Spread (%)")
    ax1.bar(models, admin_fee, bottom=base_rate, width=0.45, color="#dd6b20", label="Admin / Verification / Oracle Fee (%)")
    totals = [b + a for b, a in zip(base_rate, admin_fee)]
    for i, tot in enumerate(totals):
        ax1.text(i, tot + 0.2, f"{tot:.2f}% p.a.", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax1.set_ylim(0, 11.2)
    ax1.set_ylabel("Annualized Cost (% p.a.)", fontsize=9.5)
    ax1.set_title("Illustrative All-In Financing Cost (HK$5M, 90-Day)", fontsize=10.5, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    # Right: Cash Conversion Latency (Business Days) & Advance Rate (%)
    metrics = ["Settlement Latency\n(Days, Lower = Better)", "Advance Rate\n(% / 10, Higher = Better)"]
    trad_vals = [12.0, 8.0]   # 12 days avg (10-14d), 80% advance / 10
    chain_vals = [1.0, 8.5]   # <=1 day, 85% advance / 10
    x = [0, 1]
    w = 0.32
    b1 = ax2.bar([i - w / 2 for i in x], trad_vals, width=w, color="#718096", label="Traditional Bank Factoring")
    b2 = ax2.bar([i + w / 2 for i in x], chain_vals, width=w, color="#2f855a", label="Tokenized Receivable Pool")
    ax2.text(0 - w / 2, 12.3, "10–14d", ha="center", fontsize=8.5, fontweight="bold")
    ax2.text(0 + w / 2, 1.3, "T+0–1d", ha="center", fontsize=8.5, fontweight="bold")
    ax2.text(1 - w / 2, 8.3, "80%", ha="center", fontsize=8.5, fontweight="bold")
    ax2.text(1 + w / 2, 8.8, "85%", ha="center", fontsize=8.5, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=8.8)
    ax2.set_ylim(0, 14.5)
    ax2.set_title("Cash Conversion Speed & Advance Ratio", fontsize=10.5, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("GBA Precision Manufacturing Receivable: Illustrative Engineering-Finance Model", fontsize=11.5, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    draw_hk_rwa_stack(CHART_DIR / "hk_rwa_architecture_stack.png")
    draw_rwa_tradeoff_matrix(CHART_DIR / "rwa_vertical_positioning_matrix.png")
    draw_gba_unit_economics(CHART_DIR / "gba_receivable_unit_economics.png")
    print("Generated report charts in:", CHART_DIR)


if __name__ == "__main__":
    main()
