-- ============================================================================
-- Query 4: RWA Protocol Activity & Ticket-Size Comparison (Retail vs Institutional)
-- Target Platform: Dune Analytics (DuneSQL / Trino)
-- Description:
--   Compares monthly transaction counts, active senders, total transfer volume,
--   and median/average ticket sizes across permissioned (OUSG) vs.
--   permissionless/yield-bearing (USDY) RWA tokens.
-- ============================================================================

WITH rwa_tokens AS (
    SELECT contract_address, symbol, decimals, access_model
    FROM (
        VALUES
            (0x1b19C19393e2d034D8Ff81fb393082FcbBEE92fa, 'OUSG', 18, 'Permissioned (KYC Whitelisted)'),
            (0x96F6eF951840721AdBF46Ac996b59E0235CB985C, 'USDY', 18, 'Hybrid / Transferable Yield'),
            (0xaf37c1167910ebC994e266949387d2c7C326b879, 'rUSDY', 18, 'Rebasing Yield')
    ) AS t(contract_address, symbol, decimals, access_model)
),

daily_prices AS (
    SELECT
        date_trunc('day', minute) AS day,
        contract_address,
        AVG(price) AS usd_price
    FROM prices.usd
    WHERE blockchain = 'ethereum'
      AND minute >= CURRENT_TIMESTAMP - INTERVAL '180' DAY
      AND contract_address IN (SELECT contract_address FROM rwa_tokens)
    GROUP BY 1, 2
),

tx_enriched AS (
    SELECT
        date_trunc('month', t.evt_block_time) AS month,
        r.symbol,
        r.access_model,
        t."from" AS sender,
        (CAST(t.value AS DOUBLE) / POWER(10, r.decimals)) * COALESCE(p.usd_price, 1.0) AS tx_usd_value
    FROM erc20_ethereum.evt_Transfer t
    INNER JOIN rwa_tokens r
        ON t.contract_address = r.contract_address
    LEFT JOIN daily_prices p
        ON date_trunc('day', t.evt_block_time) = p.day
       AND t.contract_address = p.contract_address
    WHERE t.evt_block_time >= CURRENT_TIMESTAMP - INTERVAL '180' DAY
      AND t.value > UINT256 '0'
)

SELECT
    month,
    symbol,
    access_model,
    COUNT(*) AS transfer_count,
    COUNT(DISTINCT sender) AS unique_senders,
    ROUND(SUM(tx_usd_value), 2) AS total_volume_usd,
    ROUND(AVG(tx_usd_value), 2) AS avg_ticket_size_usd,
    ROUND(APPROX_PERCENTILE(tx_usd_value, 0.5), 2) AS median_ticket_size_usd
FROM tx_enriched
GROUP BY 1, 2, 3
ORDER BY month DESC, total_volume_usd DESC;
