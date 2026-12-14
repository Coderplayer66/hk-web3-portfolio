-- ============================================================================
-- Query 2: Multi-Token RWA & HKDAP Holder Concentration Distribution
-- Target Platform: Dune Analytics (DuneSQL / Trino)
-- Description:
--   Compares holder balance distributions and Top-10 concentration across
--   Ondo OUSG, Ondo USDY, and Anchorpoint HKDAP (HKMA FRS01).
--   Resolves decimals dynamically via `tokens.erc20`.
-- ============================================================================

WITH target_tokens_base AS (
    SELECT contract_address, symbol, fallback_decimals
    FROM (
        VALUES
            (0x1b19C19393e2d034D8Ff81fb393082FcbBEE92fa, 'OUSG',  18),
            (0x96F6eF951840721AdBF46Ac996b59E0235CB985C, 'USDY',  18),
            (0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA, 'HKDAP',  6)
    ) AS t(contract_address, symbol, fallback_decimals)
),

target_tokens AS (
    SELECT
        b.contract_address,
        b.symbol,
        COALESCE(e.decimals, b.fallback_decimals) AS decimals
    FROM target_tokens_base b
    LEFT JOIN tokens.erc20 e
        ON b.contract_address = e.contract_address
       AND e.blockchain = 'ethereum'
),

inflows AS (
    SELECT
        tt.symbol,
        tt.contract_address,
        t."to" AS holder,
        SUM(CAST(t.value AS DOUBLE) / POWER(10, tt.decimals)) AS received
    FROM erc20_ethereum.evt_Transfer t
    INNER JOIN target_tokens tt ON t.contract_address = tt.contract_address
    WHERE t."to" <> 0x0000000000000000000000000000000000000000
    GROUP BY 1, 2, 3
),

outflows AS (
    SELECT
        tt.symbol,
        tt.contract_address,
        t."from" AS holder,
        SUM(CAST(t.value AS DOUBLE) / POWER(10, tt.decimals)) AS sent
    FROM erc20_ethereum.evt_Transfer t
    INNER JOIN target_tokens tt ON t.contract_address = tt.contract_address
    WHERE t."from" <> 0x0000000000000000000000000000000000000000
    GROUP BY 1, 2, 3
),

balances AS (
    SELECT
        COALESCE(i.symbol, o.symbol) AS symbol,
        COALESCE(i.contract_address, o.contract_address) AS contract_address,
        COALESCE(i.holder, o.holder) AS holder_address,
        COALESCE(i.received, 0) - COALESCE(o.sent, 0) AS balance_tokens
    FROM inflows i
    FULL OUTER JOIN outflows o
        ON i.contract_address = o.contract_address
       AND i.holder = o.holder
    WHERE COALESCE(i.received, 0) - COALESCE(o.sent, 0) > 0.01
),

ranked_holders AS (
    SELECT
        symbol,
        holder_address,
        balance_tokens,
        SUM(balance_tokens) OVER (PARTITION BY symbol) AS total_tracked_supply,
        ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY balance_tokens DESC) AS holder_rank,
        CASE
            WHEN balance_tokens >= 1000000 THEN '1. Whale / Institutional (>= 1M tokens)'
            WHEN balance_tokens >= 100000  THEN '2. Fund / Corporate (100k - 1M tokens)'
            WHEN balance_tokens >= 10000   THEN '3. HNW / Accredited (10k - 100k tokens)'
            ELSE '4. Retail (< 10k tokens)'
        END AS holder_tier
    FROM balances
)

SELECT
    symbol,
    holder_tier,
    COUNT(*) AS address_count,
    ROUND(SUM(balance_tokens), 2) AS tier_balance_tokens,
    ROUND(100.0 * SUM(balance_tokens) / MAX(total_tracked_supply), 2) AS share_of_supply_pct,
    ROUND(
        100.0 * SUM(CASE WHEN holder_rank <= 10 THEN balance_tokens ELSE 0 END)
        / MAX(total_tracked_supply),
        2
    ) AS top10_contribution_pct
FROM ranked_holders
GROUP BY symbol, holder_tier
ORDER BY symbol ASC, holder_tier ASC;
