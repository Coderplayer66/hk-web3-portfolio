-- ============================================================================
-- Query 1: RWA & HK Regulated Stablecoin On-Chain Supply / Mint-Burn Flows
-- Target Platform: Dune Analytics (DuneSQL / Trino)
-- Author: Zhikang Xu (Hong Kong Web3 Research Portfolio)
-- Description:
--   Tracks daily net mint/burn volume, cumulative circulating supply, and
--   estimated USD value for institutional RWA tokens & HKMA-licensed FRS01
--   stablecoin on Ethereum Mainnet:
--     - Ondo OUSG (Short-Term US Treasuries): 0x1b19C19393e2d034D8Ff81fb393082FcbBEE92fa
--     - Ondo USDY (US Dollar Yield - Accumulating): 0x96F6eF951840721AdBF46Ac996b59E0235CB985C
--     - Ondo rUSDY (US Dollar Yield - Rebasing): 0xaf37c1167910ebC994e266949387d2c7C326b879
--     - Centrifuge CFG (Ecosystem / Governance): 0xcccCCCcCCC33D538DBC2EE4fEab0a7A1FF4e8A94
--     - Maple MPL (Legacy Governance): 0x33349B282065b0284d756F0577FB39c158F935e6
--     - Anchorpoint HKDAP (HKMA FRS01 Beta Access): 0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA
--   Uses `tokens.erc20` dynamically to resolve token decimals with fallback.
-- ============================================================================

WITH rwa_tokens_base AS (
    SELECT contract_address, symbol, fallback_decimals, category, fallback_usd_price
    FROM (
        VALUES
            (0x1b19C19393e2d034D8Ff81fb393082FcbBEE92fa, 'OUSG',  18, 'Tokenized Treasury',           105.0),
            (0x96F6eF951840721AdBF46Ac996b59E0235CB985C, 'USDY',  18, 'Tokenized Treasury',             1.05),
            (0xaf37c1167910ebC994e266949387d2c7C326b879, 'rUSDY', 18, 'Tokenized Treasury',             1.00),
            (0xcccCCCcCCC33D538DBC2EE4fEab0a7A1FF4e8A94, 'CFG',   18, 'Private Credit / RWA Infra',     0.40),
            (0x33349B282065b0284d756F0577FB39c158F935e6, 'MPL',   18, 'Private Credit',                15.0),
            (0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA, 'HKDAP',  6, 'HKMA FRS01 Stablecoin (HKD)',   0.128)
    ) AS t(contract_address, symbol, fallback_decimals, category, fallback_usd_price)
),

rwa_tokens AS (
    SELECT
        b.contract_address,
        b.symbol,
        COALESCE(e.decimals, b.fallback_decimals) AS decimals,
        b.category,
        b.fallback_usd_price
    FROM rwa_tokens_base b
    LEFT JOIN tokens.erc20 e
        ON b.contract_address = e.contract_address
       AND e.blockchain = 'ethereum'
),

mint_burn_events AS (
    SELECT
        date_trunc('day', t.evt_block_time) AS day,
        r.symbol,
        r.category,
        r.contract_address,
        MAX(r.fallback_usd_price) AS fallback_usd_price,
        SUM(
            CASE
                WHEN t."from" = 0x0000000000000000000000000000000000000000
                    THEN CAST(t.value AS DOUBLE) / POWER(10, r.decimals)
                WHEN t."to" = 0x0000000000000000000000000000000000000000
                    THEN -CAST(t.value AS DOUBLE) / POWER(10, r.decimals)
                ELSE 0
            END
        ) AS net_supply_change,
        SUM(
            CASE
                WHEN t."from" = 0x0000000000000000000000000000000000000000
                    THEN CAST(t.value AS DOUBLE) / POWER(10, r.decimals)
                ELSE 0
            END
        ) AS daily_minted,
        SUM(
            CASE
                WHEN t."to" = 0x0000000000000000000000000000000000000000
                    THEN CAST(t.value AS DOUBLE) / POWER(10, r.decimals)
                ELSE 0
            END
        ) AS daily_burned
    FROM erc20_ethereum.evt_Transfer t
    INNER JOIN rwa_tokens r
        ON t.contract_address = r.contract_address
    WHERE (
        t."from" = 0x0000000000000000000000000000000000000000
        OR t."to" = 0x0000000000000000000000000000000000000000
    )
      AND t.evt_block_time >= DATE '2024-01-01'
    GROUP BY 1, 2, 3, 4
),

daily_prices AS (
    SELECT
        date_trunc('day', minute) AS day,
        contract_address,
        AVG(price) AS avg_usd_price
    FROM prices.usd
    WHERE blockchain = 'ethereum'
      AND minute >= DATE '2024-01-01'
      AND contract_address IN (SELECT contract_address FROM rwa_tokens)
    GROUP BY 1, 2
),

cumulative_supply AS (
    SELECT
        m.day,
        m.symbol,
        m.category,
        m.contract_address,
        m.fallback_usd_price,
        m.daily_minted,
        m.daily_burned,
        m.net_supply_change,
        SUM(m.net_supply_change) OVER (
            PARTITION BY m.contract_address
            ORDER BY m.day ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS total_supply_tokens
    FROM mint_burn_events m
)

SELECT
    c.day,
    c.symbol,
    c.category,
    ROUND(c.daily_minted, 2) AS daily_minted_tokens,
    ROUND(c.daily_burned, 2) AS daily_burned_tokens,
    ROUND(c.net_supply_change, 2) AS net_supply_change_tokens,
    ROUND(c.total_supply_tokens, 2) AS circulating_supply_tokens,
    ROUND(COALESCE(p.avg_usd_price, c.fallback_usd_price), 4) AS usd_price,
    ROUND(c.total_supply_tokens * COALESCE(p.avg_usd_price, c.fallback_usd_price), 2) AS estimated_tvl_usd
FROM cumulative_supply c
LEFT JOIN daily_prices p
    ON c.day = p.day
   AND c.contract_address = p.contract_address
ORDER BY c.day DESC, estimated_tvl_usd DESC;
