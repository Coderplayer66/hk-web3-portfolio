"""Multi-Token Supply, Vesting & Differential Demand Simulation Engine (`ARB` & `ONDO`).

Models verified published tokenomics for:
1. Arbitrum (`ARB`):
   - Total / Max Supply: 10,000,000,000 ARB | TGE: 2023-03-23
   - Allocations: DAO Treasury 35.28%, Team & Advisors 26.94%, Investors 17.53%,
     User Airdrop 11.62%, Arbitrum Foundation 7.50%, Ecosystem DAO Airdrop 1.13%.
   - Vesting: Airdrops 100% at TGE; Team & Investors 1-year cliff (Mar 2024: 25%)
     followed by 36 monthly linear unlocks (~92.65M/month) through Mar 2027;
     Foundation 48-month linear; DAO Treasury governed by annual spend rate.

2. Ondo Finance (`ONDO`):
   - Total / Max Supply: 10,000,000,000 ONDO | TGE: 2024-01-18
   - Allocations: Ecosystem Growth 52.10%, Protocol Development 33.00%,
     Private Sales / Equity Investors 12.90%, Community Access Sale 2.00%.
   - Vesting: Community Access Sale (2.0%) + initial Ecosystem tranche (~12.2% of
     total supply) unlocked at TGE; remaining Ecosystem Growth, Protocol Development,
     and Private Sales subject to 1-year initial cliff (Jan 2025) followed by
     annual step unlocks across Years 1-4 (completing Jan 2029).
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

TOTAL_SUPPLY_ARB = 10_000_000_000.0
TGE_DATE = pd.Timestamp("2023-03-23")

ALLOCATIONS = {
    "DAO Treasury": 3_528_000_000.0,
    "Team & Advisors": 2_694_000_000.0,
    "Investors": 1_753_000_000.0,
    "User Airdrop": 1_162_000_000.0,
    "Arbitrum Foundation": 750_000_000.0,
    "Ecosystem DAO Airdrop": 113_000_000.0,
}

ONDO_ALLOCATIONS = {
    "Ecosystem Growth": 5_210_000_000.0,
    "Protocol Development": 3_300_000_000.0,
    "Private Investors": 1_290_000_000.0,
    "Community Access Sale": 200_000_000.0,
}


@dataclass(frozen=True)
class TokenSpec:
    """Metadata describing a supported token model."""

    symbol: str
    coingecko_id: str
    name: str
    total_supply: float
    tge_date: pd.Timestamp
    default_initial_price_usd: float
    allocations: dict[str, float]


TOKEN_SPECS: dict[str, TokenSpec] = {
    "ARB": TokenSpec(
        symbol="ARB",
        coingecko_id="arbitrum",
        name="Arbitrum (ARB)",
        total_supply=10_000_000_000.0,
        tge_date=pd.Timestamp("2023-03-23"),
        default_initial_price_usd=1.25,
        allocations=ALLOCATIONS,
    ),
    "ONDO": TokenSpec(
        symbol="ONDO",
        coingecko_id="ondo-finance",
        name="Ondo Finance (ONDO)",
        total_supply=10_000_000_000.0,
        tge_date=pd.Timestamp("2024-01-18"),
        default_initial_price_usd=0.22,
        allocations=ONDO_ALLOCATIONS,
    ),
}


@dataclass(frozen=True)
class SimulationConfig:
    """Parameters controlling supply release, lockups, and differential demand absorption."""

    token_symbol: str = "ARB"
    horizon_months: int = 48
    dao_annual_spend_pct: float = 0.05
    staking_lockup_pct: float = 0.22
    governance_escrow_pct: float = 0.10
    initial_price_usd: float = 1.25
    monthly_demand_growth: float = 0.015
    monthly_volatility: float = 0.14
    sell_pressure_sensitivity: float = 0.65
    insider_sell_weight: float = 0.70
    dao_grant_sell_weight: float = 0.30
    seed: int = 42


def _build_arb_schedule(horizon_months: int, dao_annual_spend_pct: float) -> pd.DataFrame:
    rows: list[dict] = []
    team_total = ALLOCATIONS["Team & Advisors"]
    inv_total = ALLOCATIONS["Investors"]
    found_total = ALLOCATIONS["Arbitrum Foundation"]
    dao_total = ALLOCATIONS["DAO Treasury"]

    cum_airdrop = cum_team = cum_investors = cum_foundation = cum_dao = 0.0

    for m in range(0, horizon_months + 1):
        date = TGE_DATE + pd.DateOffset(months=m)
        airdrop_unlock = (
            ALLOCATIONS["User Airdrop"] + ALLOCATIONS["Ecosystem DAO Airdrop"] if m == 0 else 0.0
        )

        if m < 12:
            team_unlock = inv_unlock = 0.0
        elif m == 12:
            team_unlock = team_total * 0.25
            inv_unlock = inv_total * 0.25
        elif m <= 48:
            team_unlock = (team_total * 0.75) / 36.0
            inv_unlock = (inv_total * 0.75) / 36.0
        else:
            team_unlock = inv_unlock = 0.0

        found_unlock = (found_total / 48.0) if (1 <= m <= 48) else 0.0

        if m == 0:
            dao_unlock = 0.0
        else:
            remaining_dao = max(0.0, dao_total - cum_dao)
            dao_unlock = min(remaining_dao, dao_total * (dao_annual_spend_pct / 12.0))

        cum_airdrop += airdrop_unlock
        cum_team += team_unlock
        cum_investors += inv_unlock
        cum_foundation += found_unlock
        cum_dao += dao_unlock

        insider_unlock = team_unlock + inv_unlock
        ecosystem_grant_unlock = found_unlock + dao_unlock
        monthly_new_unlock = airdrop_unlock + insider_unlock + ecosystem_grant_unlock
        circulating = cum_airdrop + cum_team + cum_investors + cum_foundation + cum_dao
        prev_circ = circulating - monthly_new_unlock

        rows.append(
            {
                "token_symbol": "ARB",
                "month_idx": m,
                "date": date,
                "airdrop_unlock": airdrop_unlock,
                "team_unlock": team_unlock,
                "investor_unlock": inv_unlock,
                "foundation_unlock": found_unlock,
                "dao_unlock": dao_unlock,
                "insider_unlock": insider_unlock,
                "ecosystem_grant_unlock": ecosystem_grant_unlock,
                "monthly_unlock_total": monthly_new_unlock,
                "cum_airdrop": cum_airdrop,
                "cum_team": cum_team,
                "cum_investors": cum_investors,
                "cum_foundation": cum_foundation,
                "cum_dao_spent": cum_dao,
                "circulating_supply": circulating,
                "locked_remaining": TOTAL_SUPPLY_ARB - circulating,
                "circulating_pct": (circulating / TOTAL_SUPPLY_ARB) * 100.0,
                "monthly_supply_inflation_pct": (monthly_new_unlock / prev_circ * 100.0) if (m > 0 and prev_circ > 0) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def _build_ondo_schedule(horizon_months: int) -> pd.DataFrame:
    """Build ONDO 10B supply schedule (TGE Jan 2024 + annual cliff/tranche unlocks)."""
    spec = TOKEN_SPECS["ONDO"]
    eco_total = ONDO_ALLOCATIONS["Ecosystem Growth"]
    dev_total = ONDO_ALLOCATIONS["Protocol Development"]
    priv_total = ONDO_ALLOCATIONS["Private Investors"]
    comm_total = ONDO_ALLOCATIONS["Community Access Sale"]

    # Initial Ecosystem unlock (~1.22B) + Community Access Sale (0.20B) = ~1.42B at TGE
    eco_tge = 1_220_000_000.0
    eco_locked = eco_total - eco_tge  # 3.99B unlocked across annual tranches M12, M24, M36, M48, M60

    rows: list[dict] = []
    cum_comm = cum_eco = cum_dev = cum_priv = 0.0

    for m in range(0, horizon_months + 1):
        date = spec.tge_date + pd.DateOffset(months=m)
        comm_unlock = comm_total if m == 0 else 0.0

        if m == 0:
            eco_unlock = eco_tge
            dev_unlock = priv_unlock = 0.0
        elif m in (12, 24, 36, 48, 60):
            # Annual step tranches (~1.936B/yr across Ecosystem, Dev, Private in Y1-Y4)
            tranche_share = 0.22 if m in (12, 24) else 0.1866666667
            eco_unlock = min(eco_total - cum_eco, eco_locked * tranche_share)
            dev_unlock = min(dev_total - cum_dev, dev_total * 0.25)
            priv_unlock = min(priv_total - cum_priv, priv_total * 0.25)
        else:
            # Minor monthly ecosystem liquidity drip (~15M/month) capped by remaining Ecosystem
            eco_unlock = min(max(0.0, eco_total - cum_eco), 15_000_000.0) if m > 12 else 0.0
            dev_unlock = priv_unlock = 0.0

        cum_comm += comm_unlock
        cum_eco += eco_unlock
        cum_dev += dev_unlock
        cum_priv += priv_unlock

        insider_unlock = dev_unlock + priv_unlock
        ecosystem_grant_unlock = eco_unlock
        monthly_new_unlock = comm_unlock + insider_unlock + ecosystem_grant_unlock
        circulating = cum_comm + cum_eco + cum_dev + cum_priv
        prev_circ = circulating - monthly_new_unlock

        rows.append(
            {
                "token_symbol": "ONDO",
                "month_idx": m,
                "date": date,
                "airdrop_unlock": comm_unlock,
                "team_unlock": dev_unlock,
                "investor_unlock": priv_unlock,
                "foundation_unlock": 0.0,
                "dao_unlock": eco_unlock,
                "insider_unlock": insider_unlock,
                "ecosystem_grant_unlock": ecosystem_grant_unlock,
                "monthly_unlock_total": monthly_new_unlock,
                "cum_airdrop": cum_comm,
                "cum_team": cum_dev,
                "cum_investors": cum_priv,
                "cum_foundation": 0.0,
                "cum_dao_spent": cum_eco,
                "circulating_supply": circulating,
                "locked_remaining": spec.total_supply - circulating,
                "circulating_pct": (circulating / spec.total_supply) * 100.0,
                "monthly_supply_inflation_pct": (monthly_new_unlock / prev_circ * 100.0) if (m > 0 and prev_circ > 0) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def build_monthly_vesting_schedule(
    horizon_months: int = 48,
    dao_annual_spend_pct: float = 0.05,
    token_symbol: str = "ARB",
) -> pd.DataFrame:
    """Construct month-by-month unlock and circulating supply schedule for ARB or ONDO."""
    if horizon_months < 1:
        raise ValueError("horizon_months must be >= 1")
    if not (0.0 <= dao_annual_spend_pct <= 1.0):
        raise ValueError("dao_annual_spend_pct must be between 0 and 1")

    sym = token_symbol.upper()
    if sym == "ARB":
        return _build_arb_schedule(horizon_months, dao_annual_spend_pct)
    if sym == "ONDO":
        return _build_ondo_schedule(horizon_months)
    raise ValueError(f"Unsupported token_symbol '{token_symbol}'. Choose from {list(TOKEN_SPECS)}")


def apply_demand_and_lockup_dynamics(
    schedule_df: pd.DataFrame,
    config: SimulationConfig,
) -> pd.DataFrame:
    """Compute effective liquid float, differential weighted sell overhang, and baseline path."""
    df = schedule_df.copy()
    spec = TOKEN_SPECS[config.token_symbol.upper()]
    lock_ratio = min(0.85, max(0.0, config.staking_lockup_pct + config.governance_escrow_pct))

    df["locked_in_staking_gov"] = df["circulating_supply"] * lock_ratio
    df["effective_liquid_float"] = df["circulating_supply"] - df["locked_in_staking_gov"]

    prev_float = df["effective_liquid_float"].shift(1).fillna(df["effective_liquid_float"].iloc[0])
    df["unlock_overhang_pct"] = np.where(
        df["month_idx"] == 0,
        0.0,
        (df["monthly_unlock_total"] / np.maximum(prev_float, 1.0)) * 100.0,
    )

    # Differential effective selling supply: insiders carry higher spot sell propensity than DAO/ecosystem incentives
    weighted_sell_tokens = (
        config.insider_sell_weight * df["insider_unlock"]
        + config.dao_grant_sell_weight * df["ecosystem_grant_unlock"]
    )
    df["weighted_sell_overhang_pct"] = np.where(
        df["month_idx"] == 0,
        0.0,
        (weighted_sell_tokens / np.maximum(prev_float, 1.0)) * 100.0,
    )

    prices = [config.initial_price_usd]
    for i in range(1, len(df)):
        weighted_dilution = float(df.loc[i, "weighted_sell_overhang_pct"]) / 100.0
        dilution_drag = config.sell_pressure_sensitivity * 0.65 * float(np.log1p(weighted_dilution))
        net_drift = config.monthly_demand_growth - dilution_drag
        next_p = max(0.02, prices[-1] * float(np.exp(net_drift)))
        prices.append(next_p)

    df["baseline_price_usd"] = prices
    df["circulating_mcap_usd"] = df["circulating_supply"] * df["baseline_price_usd"]
    df["fdv_usd"] = spec.total_supply * df["baseline_price_usd"]
    return df
