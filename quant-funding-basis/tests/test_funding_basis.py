"""Automated unit tests verifying anti-lookahead, basis MTM sign, cost accounting, and data integrity."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

QUANT_DIR = Path(__file__).resolve().parents[1]
if str(QUANT_DIR) not in sys.path:
    sys.path.insert(0, str(QUANT_DIR))

from run_analysis import (
    SENSITIVITY_CONFIGS,
    StrategyConfig,
    build_carry_weights,
    load_daily_panel,
    run_data_quality_checks,
    simulate_carry_portfolio,
)


class TestFundingBasisEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.panel = load_daily_panel()
        cls.base_cfg = SENSITIVITY_CONFIGS[0]

    def test_real_binance_panel_passes_data_quality(self) -> None:
        dq = run_data_quality_checks(self.panel)
        self.assertTrue(dq["passed"])
        self.assertEqual(dq["missing_grid_cells"], 0)
        self.assertEqual(dq["duplicate_rows"], 0)
        self.assertEqual(dq["null_values"], 0)
        self.assertGreaterEqual(dq["trading_days"], 1000)

    def test_strict_anti_lookahead_invariance(self) -> None:
        """Mutating future funding/prices after cutoff_date must not alter weights or returns on or before cutoff_date."""
        cutoff = pd.Timestamp("2025-06-30")
        w_orig = build_carry_weights(self.panel, self.base_cfg)
        sim_orig = simulate_carry_portfolio(self.panel, w_orig, self.base_cfg.round_trip_bps)

        mutated = self.panel.copy()
        future_mask = mutated["date"] > cutoff
        mutated.loc[future_mask, "annualized_funding_pct"] = -999.0
        mutated.loc[future_mask, "funding_daily"] = -0.05
        mutated.loc[future_mask, "basis_bps"] = 450.0

        w_mut = build_carry_weights(mutated, self.base_cfg)
        sim_mut = simulate_carry_portfolio(mutated, w_mut, self.base_cfg.round_trip_bps)

        pd.testing.assert_frame_equal(w_orig.loc[:cutoff], w_mut.loc[:cutoff])
        pd.testing.assert_series_equal(sim_orig.loc[:cutoff, "net_ret"], sim_mut.loc[:cutoff, "net_ret"])

    def test_basis_widening_produces_negative_mtm_for_short_perp(self) -> None:
        """Long Spot + Short Perp loses mark-to-market when perp premium widens (+100 bps)."""
        dates = pd.date_range("2025-01-01", periods=3, freq="D")
        toy = pd.DataFrame(
            {
                "date": dates,
                "symbol": ["BTC", "BTC", "BTC"],
                "spot_close": [100.0, 100.0, 100.0],
                "perp_close": [100.0, 101.0, 100.0],
                "funding_daily": [0.0, 0.0, 0.0],
                "basis_bps": [0.0, 100.0, 0.0],
                "annualized_funding_pct": [0.0, 0.0, 0.0],
                "funding_settlements": [3, 3, 3],
            }
        )
        w = pd.DataFrame({"BTC": [1.0, 1.0, 1.0]}, index=dates)
        res = simulate_carry_portfolio(toy, w, round_trip_bps=0.0, collateral_mult=0.5)
        self.assertAlmostEqual(float(res.iloc[1]["basis_pnl"]), -0.005, places=6)
        self.assertAlmostEqual(float(res.iloc[2]["basis_pnl"]), 0.005, places=6)

    def test_higher_transaction_costs_monotonically_reduce_net_return(self) -> None:
        w = build_carry_weights(self.panel, self.base_cfg)
        low_cost = simulate_carry_portfolio(self.panel, w, round_trip_bps=10.0)
        high_cost = simulate_carry_portfolio(self.panel, w, round_trip_bps=40.0)
        self.assertGreater(float(low_cost["equity"].iloc[-1]), float(high_cost["equity"].iloc[-1]))
        self.assertGreater(float(high_cost["cost_pnl"].sum()), float(low_cost["cost_pnl"].sum()))

    def test_hysteresis_bounds_utilization_between_zero_and_one(self) -> None:
        cfg = StrategyConfig("Test", "Test", 7, 10.0, 2.0, 24.0)
        w = build_carry_weights(self.panel, cfg)
        util = w.sum(axis=1)
        self.assertTrue((util >= -1e-9).all() and (util <= 1.0 + 1e-9).all())


if __name__ == "__main__":
    unittest.main()
