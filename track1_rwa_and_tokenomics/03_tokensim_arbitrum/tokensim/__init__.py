"""TokenSim Package — Multi-Token (ARB & ONDO) Tokenomics Simulation Engine."""

from tokensim.model import (
    ALLOCATIONS,
    ONDO_ALLOCATIONS,
    TOKEN_SPECS,
    TOTAL_SUPPLY_ARB,
    SimulationConfig,
    TokenSpec,
    apply_demand_and_lockup_dynamics,
    build_monthly_vesting_schedule,
)
from tokensim.scenarios import (
    SCENARIO_PRESETS,
    compare_arb_vs_ondo,
    compare_scenarios,
    get_scenario_config,
    run_monte_carlo,
)

__all__ = [
    "ALLOCATIONS",
    "ONDO_ALLOCATIONS",
    "SCENARIO_PRESETS",
    "TOKEN_SPECS",
    "TOTAL_SUPPLY_ARB",
    "SimulationConfig",
    "TokenSpec",
    "apply_demand_and_lockup_dynamics",
    "build_monthly_vesting_schedule",
    "compare_arb_vs_ondo",
    "compare_scenarios",
    "get_scenario_config",
    "run_monte_carlo",
]
