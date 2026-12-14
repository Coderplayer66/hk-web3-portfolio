#!/usr/bin/env python3
"""Unit tests for OFAC SDN truncation audit, multi-chain canonical screening,
and entity-name similarity sensitivity."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

from sdn_screener import (  # noqa: E402
    audit_csv_vs_xml_truncation,
    build_entity_name_benchmark,
    canonicalize_address,
    evaluate_name_thresholds,
    load_ofac_ground_truth,
    run_address_pipeline_benchmark,
)


class TestSDNScreener(unittest.TestCase):
    def test_truncation_audit_counts(self) -> None:
        gt = load_ofac_ground_truth()
        df, xml_set, csv_set = audit_csv_vs_xml_truncation(gt)
        self.assertEqual(int(df["xml_field_count"].sum()), 66)
        self.assertEqual(int(df["xml_unique_addresses"].sum()), 65)
        self.assertEqual(int(df["sdn_csv_retained_fields"].sum()), 29)
        self.assertEqual(int(df["sdn_csv_retained_unique"].sum()), 28)
        self.assertEqual(int(df["sdn_csv_dropped_unique"].sum()), 37)
        self.assertEqual(len(xml_set), 65)
        self.assertEqual(len(csv_set), 28)

    def test_canonical_eth_and_checksum_rejection(self) -> None:
        # Lowercase and mixed-case EIP-55 resolve to identical canonical key
        ok1, c1 = canonicalize_address("ETH", "0x098b716b8aaf21512996dc57eb0615e2383e2f96")
        ok2, c2 = canonicalize_address("ETH", "0x098B716B8Aaf21512996dC57EB0615e2383E2f96")
        self.assertTrue(ok1 and ok2)
        self.assertEqual(c1, c2)

        # Corrupted Base58Check Bitcoin address is rejected
        ok_bad, _ = canonicalize_address("XBT", "3Lpoy53K625zVeE47ZasiG5jGkAxJ27kh2")
        self.assertFalse(ok_bad)

    def test_pipeline_d_achieves_100_recall_and_precision(self) -> None:
        gt = load_ofac_ground_truth()
        pipe_df = run_address_pipeline_benchmark(gt)
        row_a = pipe_df.iloc[0]
        row_d = pipe_df.iloc[3]
        self.assertLess(row_a["recall_pct"], 40.0)
        self.assertEqual(row_d["recall_pct"], 100.0)
        self.assertEqual(row_d["precision_pct"], 100.0)
        self.assertEqual(row_d["fp"], 0)
        self.assertEqual(row_d["invalid_checksum_rejected"], 10)

    def test_entity_name_threshold_monotonic_fpr(self) -> None:
        gt = load_ofac_ground_truth()
        sdn_names = [e["name"] for e in gt["entities"].values()]
        bench = build_entity_name_benchmark()
        _scored, sweep = evaluate_name_thresholds(bench, sdn_names)
        fuzzy = sweep[sweep["threshold"] != "Exact"]
        fprs = list(fuzzy["false_positive_rate_pct"])
        # As threshold increases from 0.65 -> 0.90, FPR must be monotonically non-increasing
        self.assertEqual(fprs, sorted(fprs, reverse=True))


if __name__ == "__main__":
    unittest.main()
