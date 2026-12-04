"""Unit tests for TokenSim Multi-Token (ARB & ONDO) simulation engine."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from tokensim.analytics import compute_unlock_event_study, generate_daily_series_from_mc_path  # noqa: E402
from tokensim.model import (  # noqa: E402
    ALLOCATIONS,
    ONDO_ALLOCATIONS,
    TOTAL_SUPPLY_ARB,
    SimulationConfig,
    apply_demand_and_lockup_dynamics,
    build_monthly_vesting_schedule,
)
from tokensim.scenarios import compare_arb_vs_ondo, compare_scenarios, get_scenario_config, run_monte_carlo  # noqa: E402


class TestTokenSim(unittest.TestCase):
    def test_allocation_sums_equal_10b(self) -> None:
        self.assertAlmostEqual(sum(ALLOCATIONS.values()), TOTAL_SUPPLY_ARB, places=2)
        self.assertAlmostEqual(sum(ONDO_ALLOCATIONS.values()), 10_000_000_000.0, places=2)

    def test_arb_cliff_and_vesting_boundaries(self) -> None:
        df = build_monthly_vesting_schedule(horizon_months=48, dao_annual_spend_pct=0.05, token_symbol="ARB")
        self.assertAlmostEqual(df.loc[0, "circulating_supply"], 1_275_000_000.0, places=2)
        self.assertEqual(df.loc[1:11, "team_unlock"].sum(), 0.0)
        self.assertEqual(df.loc[1:11, "investor_unlock"].sum(), 0.0)
        expected_cliff_ti = (ALLOCATIONS["Team & Advisors"] + ALLOCATIONS["Investors"]) * 0.25
        self.assertAlmostEqual(df.loc[12, "insider_unlock"], expected_cliff_ti, places=2)
        self.assertTrue(df["circulating_supply"].is_monotonic_increasing)
        self.assertAlmostEqual(df.loc[48, "cum_team"], ALLOCATIONS["Team & Advisors"], places=1)
        self.assertAlmostEqual(df.loc[48, "cum_investors"], ALLOCATIONS["Investors"], places=1)

    def test_ondo_annual_tranche_schedule(self) -> None:
        df = build_monthly_vesting_schedule(horizon_months=48, token_symbol="ONDO")
        self.assertAlmostEqual(df.loc[0, "circulating_supply"], 1_420_000_000.0, places=2)
        self.assertEqual(df.loc[1:11, "insider_unlock"].sum(), 0.0)
        # Month 12 cliff unlocks 25% of Protocol Development (3.3B) + Private Investors (1.29B)
        expected_m12_insider = (3_300_000_000.0 + 1_290_000_000.0) * 0.25
        self.assertAlmostEqual(df.loc[12, "insider_unlock"], expected_m12_insider, places=2)
        self.assertTrue(df["circulating_supply"].is_monotonic_increasing)

    def test_differential_sell_pressure_weighting(self) -> None:
        sched = build_monthly_vesting_schedule(horizon_months=48, dao_annual_spend_pct=0.05, token_symbol="ARB")
        low_sell = apply_demand_and_lockup_dynamics(sched, SimulationConfig(insider_sell_weight=0.20, dao_grant_sell_weight=0.10))
        high_sell = apply_demand_and_lockup_dynamics(sched, SimulationConfig(insider_sell_weight=0.95, dao_grant_sell_weight=0.50))
        self.assertGreater(high_sell.loc[12, "weighted_sell_overhang_pct"], low_sell.loc[12, "weighted_sell_overhang_pct"])
        self.assertGreater(low_sell.loc[48, "baseline_price_usd"], high_sell.loc[48, "baseline_price_usd"])

    def test_monte_carlo_and_excess_return_study(self) -> None:
        cfg = get_scenario_config("Base Case (Balanced Adoption)", token_symbol="ARB")
        s1, p1 = run_monte_carlo(cfg, n_paths=50)
        s2, p2 = run_monte_carlo(cfg, n_paths=50)
        self.assertEqual(p1.shape, (50, 49))
        np.testing.assert_allclose(p1, p2)

        cross = compare_arb_vs_ondo(n_paths=40)
        self.assertEqual(list(cross["token"]), ["ARB", "ONDO"])

        sim_daily = generate_daily_series_from_mc_path(s1["date"], s1["mc_p50"].values, seed=101)
        eth_daily = generate_daily_series_from_mc_path(s1["date"], s1["baseline_price_usd"].values, seed=202)
        study, events_df = compute_unlock_event_study(sim_daily, s1, forward_days=14, benchmark_df=eth_daily)
        self.assertGreater(study["event_count"], 10)
        self.assertIn("excess_return_vs_eth_pct", events_df.columns)


if __name__ == "__main__":
    unittest.main()
