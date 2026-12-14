-- ============================================================================
-- Query 3: Stablecoin (USDC / USDT / HKDAP) & HK Ecosystem Liquidity Flow Monitor
-- Target Platform: Dune Analytics (DuneSQL / Trino)
-- Description:
--   Tracks daily transfer volumes, large institutional transfers (>= $100k eq.),
--   and net flows into/out of Dune community-labeled APAC/HK exchange & issuer
--   clusters via `labels.addresses`.
--   Coverage Note: Only entities labeled in Dune's public `labels.addresses`
--   table are tracked here; unlabeled HK VATPs are intentionally excluded rather
--   than guessed. Also tracks Anchorpoint HKDAP (HKMA FRS01) contract transfers.
-- ============================================================================

WITH tracked_stablecoins_base AS (
    SELECT contract_address, symbol, fallback_decimals, usd_peg_approx
    FROM (
        VALUES
            (0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48, 'USDC',  6, 1.0),
            (0xdAC17F958D2ee523a2206206994597C13D831ec7, 'USDT',  6, 1.0),
            (0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA, 'HKDAP',  6, 0.128)
    ) AS s(contract_address, symbol, fallback_decimals, usd_peg_approx)
),

tracked_stablecoins AS (
    SELECT
        b.contract_address,
        b.symbol,
        COALESCE(e.decimals, b.fallback_decimals) AS decimals,
        b.usd_peg_approx
    FROM tracked_stablecoins_base b
    LEFT JOIN tokens.erc20 e
        ON b.contract_address = e.contract_address
       AND e.blockchain = 'ethereum'
),

labeled_entities AS (
    SELECT DISTINCT
        address,
        name AS entity_label
    FROM labels.addresses
    WHERE blockchain = 'ethereum'
      AND (
          LOWER(name) LIKE '%hashkey%'
          OR LOWER(name) LIKE '%osl%'
          OR LOWER(name) LIKE '%crypto.com%'
          OR LOWER(name) LIKE '%okx%'
          OR LOWER(name) LIKE '%ondo%'
          OR LOWER(name) LIKE '%anchorpoint%'
      )
),

transfers AS (
    SELECT
        date_trunc('day', t.evt_block_time) AS day,
        s.symbol,
        (CAST(t.value AS DOUBLE) / POWER(10, s.decimals)) * s.usd_peg_approx AS amount_usd_eq,
        lf.entity_label AS from_entity,
        lt.entity_label AS to_entity
    FROM erc20_ethereum.evt_Transfer t
    INNER JOIN tracked_stablecoins s
        ON t.contract_address = s.contract_address
    LEFT JOIN labeled_entities lf ON t."from" = lf.address
    LEFT JOIN labeled_entities lt ON t."to"   = lt.address
    WHERE t.evt_block_time >= CURRENT_TIMESTAMP - INTERVAL '90' DAY
      AND (
          lf.entity_label IS NOT NULL
          OR lt.entity_label IS NOT NULL
          OR s.symbol = 'HKDAP'
      )
)

SELECT
    day,
    symbol,
    COALESCE(to_entity, from_entity, 'HKDAP On-Chain Transfer (Unlabeled Peer)') AS tracked_entity,
    ROUND(SUM(CASE WHEN to_entity IS NOT NULL OR symbol = 'HKDAP' THEN amount_usd_eq ELSE 0 END), 2) AS gross_inflow_usd_eq,
    ROUND(SUM(CASE WHEN from_entity IS NOT NULL THEN amount_usd_eq ELSE 0 END), 2) AS gross_outflow_usd_eq,
    ROUND(
        SUM(CASE WHEN to_entity IS NOT NULL THEN amount_usd_eq ELSE 0 END)
        - SUM(CASE WHEN from_entity IS NOT NULL THEN amount_usd_eq ELSE 0 END),
        2
    ) AS labeled_net_flow_usd_eq,
    COUNT(*) FILTER (WHERE amount_usd_eq >= 100000) AS institutional_tx_count_100k_plus
FROM transfers
GROUP BY 1, 2, 3
ORDER BY day DESC, gross_inflow_usd_eq DESC;
