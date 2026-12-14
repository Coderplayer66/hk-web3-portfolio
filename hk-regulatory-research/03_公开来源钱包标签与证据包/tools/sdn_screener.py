#!/usr/bin/env python3
"""OFAC SDN Sanctions Screening Audit: XML vs CSV Truncation, Multi-Chain Address
Canonicalization, and Entity-Name Fuzzy Matching Sensitivity.

Ground-truth inputs:
  - `evidence/2026-12-02_ofac_sdn_three_entities.json` (official OFAC `sdn.xml`,
    Publish_Date 12/02/2026, Record_Count 19,630; 3 crypto-designated entities,
    66 XML address fields, 65 unique digital currency addresses)
  - `csv/01_持牌VATP.csv` & `csv/05_稳定币持牌人.csv` (15 real SFC/HKMA licensed
    corporate names included as benign counterparties in name-screening evaluation)

Outputs (`outputs/` & `../../../../docs/assets/ofac/`):
  - `ofac_truncation_audit.csv`
  - `address_pipeline_comparison.csv`
  - `entity_name_benchmark.csv`
  - `name_screening_sensitivity.csv`
  - `screening_summary.json`
  - `fig1_ofac_truncation_and_pipeline_recall.png`
  - `fig2_name_screening_threshold_tradeoff.png`

Usage:
    python3 tools/sdn_screener.py
"""

from __future__ import annotations

import csv
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import shutil
import sys
import unicodedata
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TOOLS_DIR = Path(__file__).resolve().parent
PACK_DIR = TOOLS_DIR.parent
REG_DIR = PACK_DIR.parent
REPO_ROOT = REG_DIR.parent
EVIDENCE_JSON = PACK_DIR / "evidence" / "2026-12-02_ofac_sdn_three_entities.json"
OUT_DIR = PACK_DIR / "outputs"
DOCS_OFAC_DIR = REPO_ROOT / "docs" / "assets" / "ofac"

sys.path.insert(0, str(TOOLS_DIR))
from address_check import classify_eth, to_eip55, verify_non_eth  # noqa: E402

# Recorded Round-1 sdn.csv 1,000-character remark extraction counts verified on
# the same 12/02/2026 OFAC publication (see hk-regulatory-research/Data-Check-Note.md)
OBSERVED_SDN_CSV_COUNTS = {
    "27307": 8,   # LAZARUS GROUP (8/8 retained)
    "36025": 10,  # GARANTEX EUROPE OU (10/12 retained; 2 TRX addresses truncated)
    "37070": 11,  # BLENDER.IO (11/46 fields retained; 35 fields / 34 unique XBT truncated)
}

LEGAL_SUFFIXES = {
    "limited", "ltd", "llc", "inc", "incorporated", "corp", "corporation",
    "co", "company", "ou", "ag", "gmbh", "bv", "plc", "holdings", "hk",
    "hong", "kong", "hongkong",
}

PALETTE = {
    "navy": "#0f172a",
    "blue": "#0284c7",
    "amber": "#d97706",
    "grey": "#cbd5e1",
}


def load_ofac_ground_truth(json_path: Path = EVIDENCE_JSON) -> dict[str, Any]:
    return json.loads(json_path.read_text(encoding="utf-8"))


def canonicalize_address(chain: str, addr: str) -> tuple[bool, str]:
    """Validate and canonicalize a blockchain address across ETH, XBT, USDT (Omni), and TRX."""
    raw = addr.strip()
    c_up = chain.upper()
    if c_up == "ETH":
        info = classify_eth(raw)
        if not info["valid"]:
            return False, ""
        return True, info["canonical"].lower()
    info = verify_non_eth(c_up, raw)
    if not info["valid"]:
        return False, ""
    # Bech32 bc1 addresses are case-insensitive lowercase; Base58Check is case-sensitive
    return True, (raw.lower() if raw.lower().startswith("bc1") else raw)


def audit_csv_vs_xml_truncation(gt: dict[str, Any]) -> tuple[pd.DataFrame, set[str], set[str]]:
    """Compare structured sdn.xml Digital Currency Address fields against sdn.csv 1,000-char remarks."""
    rows: list[dict[str, Any]] = []
    xml_canonical_set: set[str] = set()
    csv_canonical_set: set[str] = set()
    xml_raw_set: set[str] = set()
    csv_raw_set: set[str] = set()

    for uid, ent in gt["entities"].items():
        addrs = ent["addrs"]
        csv_keep_n = OBSERVED_SDN_CSV_COUNTS[uid]
        unique_xml: list[tuple[str, str]] = []
        seen_xml: set[str] = set()
        for _f_uid, f_type, addr in addrs:
            chain = f_type.split("-")[-1].strip()
            xml_raw_set.add(addr)
            ok, canon = canonicalize_address(chain, addr)
            if ok:
                xml_canonical_set.add(canon)
            if addr not in seen_xml:
                seen_xml.add(addr)
                unique_xml.append((chain, addr))

        csv_slice = addrs[:csv_keep_n]
        seen_csv: set[str] = set()
        for _f_uid, f_type, addr in csv_slice:
            chain = f_type.split("-")[-1].strip()
            csv_raw_set.add(addr)
            ok, canon = canonicalize_address(chain, addr)
            if ok:
                csv_canonical_set.add(canon)
            seen_csv.add(addr)

        # Measure serialized remark string length for full XML address list
        remark_str = "; ".join(f"{ft} {a}" for _id, ft, a in addrs) + ";"
        unique_total = len(unique_xml)
        unique_csv = len(seen_csv)
        dropped_unique = unique_total - unique_csv
        fn_pct = (dropped_unique / unique_total * 100.0) if unique_total else 0.0

        rows.append(
            {
                "sdn_uid": uid,
                "entity_name": ent["name"],
                "programs": ", ".join(ent["programs"]),
                "xml_field_count": len(addrs),
                "xml_unique_addresses": unique_total,
                "full_remarks_char_len": len(remark_str),
                "sdn_csv_retained_fields": len(csv_slice),
                "sdn_csv_retained_unique": unique_csv,
                "sdn_csv_dropped_unique": dropped_unique,
                "csv_truncation_fn_rate_pct": round(fn_pct, 2),
            }
        )

    df = pd.DataFrame(rows)
    return df, xml_canonical_set, csv_canonical_set


def _corrupt_address(chain: str, addr: str) -> str:
    """Flip the final character to create a deterministic invalid-checksum test case."""
    last = addr[-1]
    if chain == "ETH":
        # Make length invalid (39 hex chars) so Ethereum format check rejects it
        return addr[:-1]
    replacement = "2" if last != "2" else "3"
    return addr[:-1] + replacement


def run_address_pipeline_benchmark(gt: dict[str, Any]) -> pd.DataFrame:
    """Evaluate 4 screening pipelines on a 100-query multi-chain test suite.

    Query composition (100 deterministic queries):
      - 28 unique sanctioned addresses present in `sdn.csv` (exact case; 29 fields incl. 1 duplicate)
      - 37 unique sanctioned addresses present ONLY in `sdn.xml` (truncated in `sdn.csv`)
      - 15 sanctioned ETH addresses converted to lowercase (as emitted by RPC logs / Dune)
      - 10 checksum/format-corrupted addresses (must be rejected as malformed)
      - 10 benign verified Ethereum RWA/stablecoin contracts & standard addresses
    """
    xml_raw: set[str] = set()
    csv_raw: set[str] = set()
    xml_canon: set[str] = set()
    csv_canon: set[str] = set()

    csv_retained_queries: list[tuple[str, str]] = []
    xml_only_queries: list[tuple[str, str]] = []
    eth_sanctioned: list[str] = []

    for uid, ent in gt["entities"].items():
        keep_n = OBSERVED_SDN_CSV_COUNTS[uid]
        seen_ent: set[str] = set()
        for idx, (_f_uid, f_type, addr) in enumerate(ent["addrs"]):
            chain = f_type.split("-")[-1].strip()
            xml_raw.add(addr)
            ok, canon = canonicalize_address(chain, addr)
            if ok:
                xml_canon.add(canon)
            if idx < keep_n:
                csv_raw.add(addr)
                if ok:
                    csv_canon.add(canon)
            if addr not in seen_ent:
                seen_ent.add(addr)
                if idx < keep_n:
                    csv_retained_queries.append((chain, addr))
                else:
                    xml_only_queries.append((chain, addr))
                if chain == "ETH":
                    eth_sanctioned.append(addr)

    assert len(csv_retained_queries) == 28
    assert len(xml_only_queries) == 37
    assert len(eth_sanctioned) == 15

    queries: list[dict[str, Any]] = []
    for chain, addr in csv_retained_queries:
        queries.append({"chain": chain, "address": addr, "is_sanctioned": True, "slice": "csv_retained"})
    for chain, addr in xml_only_queries:
        queries.append({"chain": chain, "address": addr, "is_sanctioned": True, "slice": "xml_only_truncated"})
    for addr in eth_sanctioned:
        queries.append({"chain": "ETH", "address": addr.lower(), "is_sanctioned": True, "slice": "lowercase_rpc_eth"})

    # 10 malformed / checksum-corrupted addresses (non-ETH Base58Check bit-flips + truncated ETH)
    non_eth_samples = [(c, a) for c, a in (csv_retained_queries + xml_only_queries) if c != "ETH"][:8]
    corrupted_samples = [(c, _corrupt_address(c, a)) for c, a in non_eth_samples] + [
        ("ETH", eth_sanctioned[0][:-1]),
        ("ETH", "0xZZZ9cFad3877F21d41Da833E2F775dB0569eE3D9"),
    ]
    for chain, addr in corrupted_samples:
        queries.append({"chain": chain, "address": addr, "is_sanctioned": False, "slice": "corrupted_checksum"})

    benign_eth = [
        "0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA",  # Anchorpoint HKDAP (FRS01)
        "0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92",  # Ondo OUSG
        "0x96F6eF951840721AdBF46Ac996b59E0235CB985C",  # Ondo USDY
        "0xaf37c1167910ebC994e266949387d2c7C326b879",  # Ondo rUSDY
        "0xcccCCCcCCC33D538DBC2EE4fEab0a7A1FF4e8A94",  # Centrifuge CFG
        "0x33349B282065b0284d756F0577FB39c158F935e6",  # Maple MPL
        "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # Circle USDC
        "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # Tether USDT
        "0x6B175474E89094C44Da98b954EedeAC495271d0F",  # Maker DAI
        "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH9
    ]
    for addr in benign_eth:
        queries.append({"chain": "ETH", "address": to_eip55(addr), "is_sanctioned": False, "slice": "benign_contract"})

    assert len(queries) == 100

    pipelines = [
        ("A. sdn.csv + Raw Case-Sensitive Match", "csv_raw"),
        ("B. sdn.csv + Multi-Chain Canonical Match", "csv_canon"),
        ("C. sdn.xml + Raw Case-Sensitive Match", "xml_raw"),
        ("D. sdn.xml + Multi-Chain Checksum & Canonical Match", "xml_canon"),
    ]

    results: list[dict[str, Any]] = []
    for label, mode in pipelines:
        tp = fp = tn = fn = invalid_caught = 0
        for q in queries:
            chain, addr, truth = q["chain"], q["address"], q["is_sanctioned"]
            valid, canon = canonicalize_address(chain, addr)
            if mode in ("csv_canon", "xml_canon") and not valid:
                invalid_caught += 1
            if mode == "csv_raw":
                hit = addr in csv_raw
            elif mode == "csv_canon":
                hit = valid and (canon in csv_canon)
            elif mode == "xml_raw":
                hit = addr in xml_raw
            else:
                hit = valid and (canon in xml_canon)

            if truth and hit:
                tp += 1
            elif truth and not hit:
                fn += 1
            elif (not truth) and hit:
                fp += 1
            else:
                tn += 1

        recall = tp / (tp + fn) * 100.0
        precision = tp / (tp + fp) * 100.0 if (tp + fp) else 0.0
        results.append(
            {
                "pipeline": label,
                "total_queries": len(queries),
                "sanctioned_queries": tp + fn,
                "tp": tp,
                "fn": fn,
                "fp": fp,
                "tn": tn,
                "invalid_checksum_rejected": invalid_caught,
                "recall_pct": round(recall, 2),
                "precision_pct": round(precision, 2),
                "fn_rate_pct": round(100.0 - recall, 2),
            }
        )
    return pd.DataFrame(results)


def normalize_entity_name(name: str) -> tuple[str, list[str]]:
    """Fold Unicode diacritics, strip punctuation, and separate core vs legal-suffix tokens."""
    folded = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    cleaned = re.sub(r"[^a-z0-9]+", " ", folded).strip()
    tokens = [t for t in cleaned.split() if t]
    core_tokens = [t for t in tokens if t not in LEGAL_SUFFIXES]
    if not core_tokens:
        core_tokens = tokens
    return " ".join(core_tokens), core_tokens


def entity_similarity(query: str, target: str) -> float:
    """Compute composite token-sort + primary-identifier similarity in [0, 1]."""
    q_str, q_toks = normalize_entity_name(query)
    t_str, t_toks = normalize_entity_name(target)
    if not q_str or not t_str:
        return 0.0
    seq_full = SequenceMatcher(None, q_str, t_str).ratio()
    seq_sorted = SequenceMatcher(None, " ".join(sorted(q_toks)), " ".join(sorted(t_toks))).ratio()
    lead_sim = SequenceMatcher(None, q_toks[0], t_toks[0]).ratio()
    return round(0.45 * max(seq_full, seq_sorted) + 0.35 * seq_full + 0.20 * lead_sim, 4)


def build_entity_name_benchmark() -> pd.DataFrame:
    """Construct a transparent 40-case entity-name benchmark (16 sanctioned variants, 24 benign)."""
    vatp_csv = REG_DIR / "01_香港虚拟资产公开生态图" / "csv" / "01_持牌VATP.csv"
    frs_csv = REG_DIR / "01_香港虚拟资产公开生态图" / "csv" / "05_稳定币持牌人.csv"

    benign_licensed: list[str] = []
    with vatp_csv.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            benign_licensed.append(row["公司英文名称"].strip())
    with frs_csv.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            benign_licensed.append(row["持牌人名称（原文）"].strip())

    positive_cases = [
        ("LAZARUS GROUP", "LAZARUS GROUP", "exact_official"),
        ("Lazarus Group", "LAZARUS GROUP", "case_variant"),
        ("Lazarus Grp", "LAZARUS GROUP", "abbreviation"),
        ("LazarusGroup", "LAZARUS GROUP", "concatenated"),
        ("The Lazarus Group", "LAZARUS GROUP", "prefix_noise"),
        ("GARANTEX EUROPE OU", "GARANTEX EUROPE OU", "exact_official"),
        ("Garantex Europe OÜ", "GARANTEX EUROPE OU", "estonian_diacritic"),
        ("Garantex Europe Limited", "GARANTEX EUROPE OU", "legal_suffix_swap"),
        ("Garantex Europe", "GARANTEX EUROPE OU", "suffix_dropped"),
        ("Europe Garantex OU", "GARANTEX EUROPE OU", "token_reorder"),
        ("Garantx Europe OU", "GARANTEX EUROPE OU", "single_char_typo"),
        ("BLENDER.IO", "BLENDER.IO", "exact_official"),
        ("Blender.io", "BLENDER.IO", "case_variant"),
        ("Blender IO", "BLENDER.IO", "punctuation_space"),
        ("Blender-io Mixing Service", "BLENDER.IO", "descriptor_appended"),
        ("Blendr.io", "BLENDER.IO", "single_char_typo"),
    ]

    lookalike_benign = [
        ("Blender Foundation", "benign_lookalike_opensource"),
        ("Blender Institute B.V.", "benign_lookalike_opensource"),
        ("Lazarus Asset Management Limited", "benign_lookalike_finance"),
        ("Lazarus Capital Partners LLC", "benign_lookalike_finance"),
        ("Garant Logistics Europe GmbH", "benign_lookalike_corporate"),
        ("European Digital Asset Exchange Limited", "benign_lookalike_web3"),
        ("Group Financial Services (HK) Limited", "benign_generic_token"),
        ("Cyber Group Technology Limited", "benign_generic_token"),
        ("Anchorpoint Holdings Limited", "benign_hk_affiliate"),
    ]

    rows: list[dict[str, Any]] = []
    for q, target, kind in positive_cases:
        rows.append({"query_name": q, "is_sanctioned": True, "matched_sdn_target": target, "case_type": kind})
    for name in benign_licensed:
        rows.append({"query_name": name, "is_sanctioned": False, "matched_sdn_target": "", "case_type": "hk_licensed_institution"})
    for name, kind in lookalike_benign:
        rows.append({"query_name": name, "is_sanctioned": False, "matched_sdn_target": "", "case_type": kind})

    assert len(rows) == 40
    return pd.DataFrame(rows)


def evaluate_name_thresholds(bench_df: pd.DataFrame, sdn_names: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    scored = bench_df.copy()
    best_scores: list[float] = []
    best_targets: list[str] = []
    exact_hits: list[bool] = []

    sdn_upper = {n.upper(): n for n in sdn_names}
    for q in scored["query_name"]:
        exact_hits.append(q.strip().upper() in sdn_upper)
        sims = [(entity_similarity(q, s), s) for s in sdn_names]
        top_score, top_name = max(sims, key=lambda x: x[0])
        best_scores.append(top_score)
        best_targets.append(top_name)

    scored["exact_match"] = exact_hits
    scored["best_similarity"] = best_scores
    scored["closest_sdn_entity"] = best_targets

    sweep_rows: list[dict[str, Any]] = []
    configs: list[tuple[str, float | None]] = [
        ("Exact Uppercase String Match", None),
        ("Fuzzy Token-Composite >= 0.65 (Loose)", 0.65),
        ("Fuzzy Token-Composite >= 0.75 (Balanced)", 0.75),
        ("Fuzzy Token-Composite >= 0.82 (Production Default)", 0.82),
        ("Fuzzy Token-Composite >= 0.90 (Strict)", 0.90),
    ]

    for label, thresh in configs:
        preds = scored["exact_match"] if thresh is None else (scored["best_similarity"] >= thresh)
        truth = scored["is_sanctioned"]
        tp = int((truth & preds).sum())
        fn = int((truth & (~preds)).sum())
        fp = int(((~truth) & preds).sum())
        tn = int(((~truth) & (~preds)).sum())
        recall = tp / (tp + fn) * 100.0
        precision = tp / (tp + fp) * 100.0 if (tp + fp) else 0.0
        fpr = fp / (fp + tn) * 100.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        sweep_rows.append(
            {
                "configuration": label,
                "threshold": "Exact" if thresh is None else f"{thresh:.2f}",
                "tp": tp,
                "fn": fn,
                "fp": fp,
                "tn": tn,
                "recall_pct": round(recall, 2),
                "precision_pct": round(precision, 2),
                "f1_pct": round(f1, 2),
                "false_positive_rate_pct": round(fpr, 2),
                "review_alert_rate_pct": round((tp + fp) / len(scored) * 100.0, 2),
            }
        )

    return scored, pd.DataFrame(sweep_rows)


def render_ofac_charts(trunc_df: pd.DataFrame, pipe_df: pd.DataFrame, sweep_df: pd.DataFrame, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.8,
        }
    )
    saved: list[Path] = []

    # Figure 1: sdn.csv Truncation Drop vs Address Pipeline Recall
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=180)
    fig.patch.set_facecolor("#ffffff")

    entities = ["Lazarus Group\n(UID 27307)", "Garantex Europe\n(UID 36025)", "Blender.io\n(UID 37070)"]
    retained = trunc_df["sdn_csv_retained_unique"].values
    dropped = trunc_df["sdn_csv_dropped_unique"].values
    x = np.arange(len(entities))

    ax1.set_facecolor("#ffffff")
    ax1.bar(x, retained, width=0.52, color=PALETTE["navy"], label="Retained in sdn.csv (28 unique)")
    ax1.bar(x, dropped, bottom=retained, width=0.52, color=PALETTE["amber"], label="Truncated >1,000 chars (37 FN)")
    for idx, (r, d) in enumerate(zip(retained, dropped)):
        tot = r + d
        ax1.text(idx, tot + 1.0, f"{r}/{tot} kept\n({d} missed)", ha="center", va="bottom", fontsize=8.5, color="#0f172a")
    ax1.set_xticks(x)
    ax1.set_xticklabels(entities, fontsize=9)
    ax1.set_ylim(0, 54)
    ax1.set_ylabel("Unique Sanctioned Addresses", fontsize=9.5, color="#334155")
    ax1.set_title("A. OFAC sdn.csv Remarks Truncation (12/02/2026)", fontsize=11, fontweight="bold", color="#0f172a", loc="left")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", color="#e2e8f0", alpha=0.8)
    ax1.legend(loc="upper left", frameon=True, facecolor="#ffffff", edgecolor="#e2e8f0", fontsize=8.5)

    ax2.set_facecolor("#ffffff")
    short_labels = [
        "A. sdn.csv +\nRaw String",
        "B. sdn.csv +\nCanonical",
        "C. sdn.xml +\nRaw String",
        "D. sdn.xml +\nCanonical + Checksum",
    ]
    recalls = pipe_df["recall_pct"].values
    colors_p = [PALETTE["amber"], PALETTE["amber"], PALETTE["blue"], PALETTE["navy"]]
    y = np.arange(len(short_labels))
    bars = ax2.barh(y, recalls, height=0.55, color=colors_p, alpha=0.92)
    for bar, rec, fn in zip(bars, recalls, pipe_df["fn"].values):
        ax2.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2, f"{rec:.1f}% ({fn} FN)", va="center", fontsize=9, color="#0f172a")
    ax2.set_yticks(y)
    ax2.set_yticklabels(short_labels, fontsize=9)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 122)
    ax2.set_xlabel("Sanctioned Address Recall (%) on 80 Positive Queries", fontsize=9.5, color="#334155")
    ax2.set_title("B. Multi-Chain Address Screening Recall (0% FP)", fontsize=11, fontweight="bold", color="#0f172a", loc="left")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle="--", color="#e2e8f0", alpha=0.8)

    fig.tight_layout()
    p1 = out_dir / "fig1_ofac_truncation_and_pipeline_recall.png"
    fig.savefig(p1, dpi=180)
    plt.close(fig)
    saved.append(p1)

    # Figure 2: Entity Name Fuzzy Threshold Sweep
    fuzzy_only = sweep_df[sweep_df["threshold"] != "Exact"].copy()
    fig, ax = plt.subplots(figsize=(9.5, 4.4), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")

    t_vals = [float(v) for v in fuzzy_only["threshold"]]
    ax.plot(t_vals, fuzzy_only["recall_pct"], marker="o", linewidth=2.2, color=PALETTE["navy"], label="Sanctioned Variant Recall (%)")
    ax.plot(t_vals, fuzzy_only["precision_pct"], marker="s", linewidth=2.2, color=PALETTE["blue"], label="Alert Precision (%)")
    ax.plot(t_vals, fuzzy_only["false_positive_rate_pct"], marker="^", linewidth=2.2, linestyle="--", color=PALETTE["amber"], label="Benign Counterparty False-Positive Rate (%)")

    ax.axvline(0.82, color="#64748b", linestyle=":", linewidth=1.2)
    ax.text(0.823, 52, "Default = 0.82\n(Zero FP on 15 HK\nLicensed Entities)", fontsize=8.5, color="#334155")

    ax.set_xticks(t_vals)
    ax.set_ylim(-3, 108)
    ax.set_xlabel("Composite Token-Similarity Alert Threshold", fontsize=10, color="#334155")
    ax.set_ylabel("Rate (%)", fontsize=10, color="#334155")
    ax.set_title("Entity Name Screening Sensitivity (40-Case Benchmark: 16 Sanctioned Variants, 24 Benign)", fontsize=11, fontweight="bold", color="#0f172a", loc="left", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", color="#e2e8f0", alpha=0.8)
    ax.legend(loc="center left", frameon=True, facecolor="#ffffff", edgecolor="#e2e8f0", fontsize=9)

    fig.tight_layout()
    p2 = out_dir / "fig2_name_screening_threshold_tradeoff.png"
    fig.savefig(p2, dpi=180)
    plt.close(fig)
    saved.append(p2)

    return saved


def run_all() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_OFAC_DIR.mkdir(parents=True, exist_ok=True)

    gt = load_ofac_ground_truth()
    trunc_df, _xml_set, _csv_set = audit_csv_vs_xml_truncation(gt)
    pipe_df = run_address_pipeline_benchmark(gt)

    sdn_names = [ent["name"] for ent in gt["entities"].values()]
    bench_df = build_entity_name_benchmark()
    scored_df, sweep_df = evaluate_name_thresholds(bench_df, sdn_names)

    trunc_df.to_csv(OUT_DIR / "ofac_truncation_audit.csv", index=False)
    pipe_df.to_csv(OUT_DIR / "address_pipeline_comparison.csv", index=False)
    scored_df.to_csv(OUT_DIR / "entity_name_benchmark.csv", index=False)
    sweep_df.to_csv(OUT_DIR / "name_screening_sensitivity.csv", index=False)

    charts = render_ofac_charts(trunc_df, pipe_df, sweep_df, OUT_DIR)
    for ch in charts:
        shutil.copy2(ch, DOCS_OFAC_DIR / ch.name)

    total_xml_unique = int(trunc_df["xml_unique_addresses"].sum())
    total_csv_kept = int(trunc_df["sdn_csv_retained_unique"].sum())
    total_csv_dropped = int(trunc_df["sdn_csv_dropped_unique"].sum())

    summary = {
        "ofac_publish_date": gt["publish"]["Publish_Date"],
        "ofac_record_count": int(gt["publish"]["Record_Count"]),
        "xml_last_modified_gmt": gt["xml_last_modified_gmt"],
        "csv_last_modified_gmt": gt["csv_last_modified_gmt"],
        "audited_entities": len(gt["entities"]),
        "total_xml_address_fields": int(trunc_df["xml_field_count"].sum()),
        "total_xml_unique_addresses": total_xml_unique,
        "total_csv_retained_unique": total_csv_kept,
        "total_csv_dropped_unique": total_csv_dropped,
        "overall_csv_truncation_fn_rate_pct": round(total_csv_dropped / total_xml_unique * 100.0, 2),
        "address_pipelines": pipe_df.to_dict(orient="records"),
        "name_threshold_sweep": sweep_df.to_dict(orient="records"),
    }
    (OUT_DIR / "screening_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_all()
    print(json.dumps(res, indent=2))
