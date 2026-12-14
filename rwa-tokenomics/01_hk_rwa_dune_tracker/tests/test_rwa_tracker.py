"""Unit tests for the HK RWA Dune Tracker Python pipeline and SQL suite."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from scripts.fetch_rwa_metrics import (  # noqa: E402
    analyze_rwa_metrics,
    bucket_ticket_size,
    compute_hhi_and_top_share,
    generate_demo_rwa_data,
)


class TestRWATracker(unittest.TestCase):
    def test_ticket_size_bucketing(self) -> None:
        self.assertIn("Whale", bucket_ticket_size(1_500_000))
        self.assertIn("Fund", bucket_ticket_size(250_000))
        self.assertIn("HNW", bucket_ticket_size(25_000))
        self.assertIn("Retail", bucket_ticket_size(500))

    def test_hhi_and_top_share(self) -> None:
        # Equal distribution across 4 holders -> HHI = 4 * 25^2 = 2500
        metrics = compute_hhi_and_top_share([100.0, 100.0, 100.0, 100.0], top_n=2)
        self.assertEqual(metrics["hhi"], 2500.0)
        self.assertEqual(metrics["top_n_share_pct"], 50.0)
        self.assertEqual(metrics["holder_count"], 4)

    def test_demo_pipeline_summary_conservation(self) -> None:
        df = generate_demo_rwa_data(days=120, seed=7)
        res = analyze_rwa_metrics(df, is_demo=True)
        self.assertEqual(res.kpis["tracked_protocols"], 5)
        self.assertAlmostEqual(res.summary_table["market_share_pct"].sum(), 100.0, delta=0.1)
        self.assertGreater(res.kpis["total_tracked_tvl_usd"], 0)

    def test_sql_files_present_and_nonempty(self) -> None:
        sql_dir = BASE_DIR / "sql"
        expected = [
            "01_rwa_token_supply_tvl.sql",
            "02_rwa_holder_concentration.sql",
            "03_stablecoin_hk_flow_monitor.sql",
            "04_rwa_protocol_comparison.sql",
        ]
        hkdap = "0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA"
        for fname in expected:
            fpath = sql_dir / fname
            self.assertTrue(fpath.exists(), f"Missing SQL file: {fname}")
            content = fpath.read_text(encoding="utf-8")
            self.assertIn("SELECT", content.upper())
            if fname in ("01_rwa_token_supply_tvl.sql", "02_rwa_holder_concentration.sql", "03_stablecoin_hk_flow_monitor.sql"):
                self.assertIn(hkdap, content)
                self.assertIn("tokens.erc20", content)


if __name__ == "__main__":
    unittest.main()
