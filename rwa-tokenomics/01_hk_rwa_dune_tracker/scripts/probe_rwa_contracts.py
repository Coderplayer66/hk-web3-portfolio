"""Live Ethereum Mainnet JSON-RPC probe for RWA & HKMA FRS01 ERC-20 contracts.

Verifies live contract deployment, bytecode size, ERC-20 metadata (`name`,
`symbol`, `decimals`, `totalSupply`), and recent `Transfer` event decomposition
across the 6 Ethereum Mainnet contracts defined in `sql/01_rwa_token_supply_tvl.sql`.

Also implements deterministic `evt_Transfer` classification rules for 3-layer
supply reconciliation (distinguishing zero-address Mint/Burn from `0x...dEaD`
sink transfers that leave `totalSupply()` unchanged).

Usage:
    python3 scripts/probe_rwa_contracts.py
    python3 scripts/probe_rwa_contracts.py --lookback 2000
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DEFAULT_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://1rpc.io/eth",
    "https://eth.llamarpc.com",
]

SEL_NAME = "0x06fdde03"
SEL_SYMBOL = "0x95d89b41"
SEL_DECIMALS = "0x313ce567"
SEL_TOTAL_SUPPLY = "0x18160ddd"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

ZERO_ADDR = "0x" + "0" * 40
DEAD_ADDRS = {
    "0x000000000000000000000000000000000000dead",
    "0x0000000000000000000000000000000000000001",
}

# Exact 6 contracts tracked in sql/01_rwa_token_supply_tvl.sql
RWA_CONTRACTS: list[dict[str, Any]] = [
    {
        "label": "Ondo OUSG",
        "expected_symbol": "OUSG",
        "category": "Tokenized Treasury",
        "issuer_jurisdiction": "US / Global (Qualified Purchasers)",
        "supply_mechanic": "Non-rebasing share token (NAV appreciates)",
        "address": "0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92",
    },
    {
        "label": "Ondo USDY",
        "expected_symbol": "USDY",
        "category": "Tokenized Treasury",
        "issuer_jurisdiction": "Non-US Institutional / Accredited",
        "supply_mechanic": "Accumulating yield token (NAV appreciates)",
        "address": "0x96F6eF951840721AdBF46Ac996b59E0235CB985C",
    },
    {
        "label": "Ondo rUSDY",
        "expected_symbol": "rUSDY",
        "category": "Tokenized Treasury",
        "issuer_jurisdiction": "Non-US Institutional / Accredited",
        "supply_mechanic": "Rebasing wrapper ($1.00 target; share multiplier updates)",
        "address": "0xaf37c1167910ebC994e266949387d2c7C326b879",
    },
    {
        "label": "Centrifuge CFG",
        "expected_symbol": "CFG",
        "category": "Private Credit / RWA Infra",
        "issuer_jurisdiction": "DeFi / RWA Infrastructure",
        "supply_mechanic": "Wrapped ERC-20 governance & pool security token",
        "address": "0xcccCCCcCCC33D538DBC2EE4fEab0a7A1FF4e8A94",
    },
    {
        "label": "Maple Finance MPL",
        "expected_symbol": "MPL",
        "category": "Private Credit",
        "issuer_jurisdiction": "DeFi / Institutional Credit",
        "supply_mechanic": "Fixed/governance ERC-20 (migrating to SYRUP)",
        "address": "0x33349B282065b0284d756F0577FB39c158F935e6",
    },
    {
        "label": "Anchorpoint HKDAP",
        "expected_symbol": "HKDAP",
        "category": "HKMA FRS01 Regulated Stablecoin (HKD)",
        "issuer_jurisdiction": "Hong Kong (HKMA Cap. 656 Licence FRS01)",
        "supply_mechanic": "Fiat-referenced HKD par token (6 decimals)",
        "address": "0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA",
    },
]


def abi_decode_uint256(hex_data: str) -> int:
    clean = hex_data.removeprefix("0x")
    if not clean:
        return 0
    return int(clean[:64], 16)


def abi_decode_string(hex_data: str) -> str:
    clean = hex_data.removeprefix("0x")
    if len(clean) < 64:
        return ""
    raw = bytes.fromhex(clean)
    offset = int.from_bytes(raw[:32], "big")
    if offset == 32 and len(raw) >= 64:
        str_len = int.from_bytes(raw[32:64], "big")
        payload = raw[64 : 64 + str_len]
        return payload.decode("utf-8", errors="replace").rstrip("\x00")
    return raw[:32].rstrip(b"\x00").decode("utf-8", errors="replace")


def classify_transfer_event(from_addr: str, to_addr: str, amount: float) -> dict[str, Any]:
    """Classify an ERC-20 Transfer event and its exact delta on `totalSupply()`.

    Rules:
      - Mint: `from == 0x0` and `to != 0x0` -> `+amount` net supply delta.
      - Burn: `to == 0x0` and `from != 0x0` -> `-amount` net supply delta.
      - Zero-to-zero edge case: `0.0` supply delta.
      - Sink transfer (`to in DEAD_ADDRS`): `0.0` delta on `totalSupply()` (tokens
        remain in ERC-20 `totalSupply()` even though economically locked).
      - Normal transfer (`from != 0x0` and `to != 0x0`): `0.0` supply delta.
    """
    f_norm = from_addr.lower()
    t_norm = to_addr.lower()
    if f_norm == ZERO_ADDR and t_norm == ZERO_ADDR:
        return {"event_type": "zero_noop", "total_supply_delta": 0.0, "affects_total_supply": False}
    if f_norm == ZERO_ADDR:
        return {"event_type": "mint", "total_supply_delta": float(amount), "affects_total_supply": True}
    if t_norm == ZERO_ADDR:
        return {"event_type": "burn", "total_supply_delta": -float(amount), "affects_total_supply": True}
    if t_norm in DEAD_ADDRS:
        return {
            "event_type": "dead_address_sink",
            "total_supply_delta": 0.0,
            "affects_total_supply": False,
        }
    return {"event_type": "normal_transfer", "total_supply_delta": 0.0, "affects_total_supply": False}


def summarize_logs(logs: list[dict[str, Any]], decimals: int) -> dict[str, Any]:
    counts = {"mint": 0, "burn": 0, "dead_address_sink": 0, "normal_transfer": 0, "zero_noop": 0}
    net_delta = 0.0
    minted_vol = 0.0
    burned_vol = 0.0
    p2p_vol = 0.0
    unique_non_zero: set[str] = set()

    for log in logs:
        topics = log.get("topics", [])
        if len(topics) < 3:
            continue
        f_addr = "0x" + topics[1][-40:].lower()
        t_addr = "0x" + topics[2][-40:].lower()
        amt = abi_decode_uint256(log.get("data", "0x0")) / (10 ** decimals)
        cls = classify_transfer_event(f_addr, t_addr, amt)
        etype = cls["event_type"]
        counts[etype] = counts.get(etype, 0) + 1
        net_delta += cls["total_supply_delta"]
        if etype == "mint":
            minted_vol += amt
        elif etype == "burn":
            burned_vol += amt
        else:
            p2p_vol += amt

        if f_addr != ZERO_ADDR:
            unique_non_zero.add(f_addr)
        if t_addr != ZERO_ADDR:
            unique_non_zero.add(t_addr)

    return {
        "total_events": len(logs),
        "mint_events": counts["mint"],
        "burn_events": counts["burn"],
        "dead_sink_events": counts["dead_address_sink"],
        "normal_transfer_events": counts["normal_transfer"],
        "minted_tokens_window": round(minted_vol, 4),
        "burned_tokens_window": round(burned_vol, 4),
        "p2p_volume_tokens_window": round(p2p_vol, 4),
        "net_supply_delta_window": round(net_delta, 4),
        "unique_active_addresses_window": len(unique_non_zero),
    }


def rpc_call(rpc_url: str, method: str, params: list[Any], timeout: int = 15) -> Any:
    resp = requests.post(
        rpc_url,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        timeout=timeout,
    )
    resp.raise_for_status()
    body = resp.json()
    if "error" in body:
        raise RuntimeError(f"RPC error ({method}): {body['error']}")
    return body["result"]


def probe_single_contract(entry: dict[str, Any], rpc_urls: list[str], lookback_blocks: int = 2000) -> dict[str, Any]:
    address = entry["address"]
    errors: list[str] = []
    for url in rpc_urls:
        try:
            code = rpc_call(url, "eth_getCode", [address, "latest"])
            is_contract = code not in ("0x", "0x0", "")
            latest_block = int(rpc_call(url, "eth_blockNumber", []), 16)
            name = abi_decode_string(rpc_call(url, "eth_call", [{"to": address, "data": SEL_NAME}, "latest"]))
            symbol = abi_decode_string(rpc_call(url, "eth_call", [{"to": address, "data": SEL_SYMBOL}, "latest"]))
            decimals = abi_decode_uint256(rpc_call(url, "eth_call", [{"to": address, "data": SEL_DECIMALS}, "latest"]))
            raw_supply = abi_decode_uint256(rpc_call(url, "eth_call", [{"to": address, "data": SEL_TOTAL_SUPPLY}, "latest"]))
            human_supply = raw_supply / (10 ** decimals) if decimals <= 36 else 0.0

            log_summary: dict[str, Any] = {}
            used_window = 0
            for win in (lookback_blocks, 1000, 250):
                try:
                    logs = rpc_call(
                        url,
                        "eth_getLogs",
                        [
                            {
                                "address": address,
                                "fromBlock": hex(max(0, latest_block - win)),
                                "toBlock": "latest",
                                "topics": [TRANSFER_TOPIC],
                            }
                        ],
                    )
                    used_window = win
                    log_summary = summarize_logs(logs, decimals=decimals or 18)
                    break
                except Exception:
                    continue

            return {
                "label": entry["label"],
                "category": entry["category"],
                "issuer_jurisdiction": entry["issuer_jurisdiction"],
                "supply_mechanic": entry["supply_mechanic"],
                "contract_address": address,
                "erc20_name": name,
                "erc20_symbol": symbol,
                "decimals": decimals,
                "total_supply_tokens": round(human_supply, 2),
                "bytecode_bytes": (len(code) - 2) // 2 if is_contract else 0,
                "latest_block": latest_block,
                "log_window_blocks": used_window,
                "window_events": log_summary.get("total_events", 0),
                "window_mints": log_summary.get("mint_events", 0),
                "window_burns": log_summary.get("burn_events", 0),
                "window_normal_transfers": log_summary.get("normal_transfer_events", 0),
                "window_active_addrs": log_summary.get("unique_active_addresses_window", 0),
                "rpc_endpoint": url,
                "probed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        except Exception as exc:
            errors.append(f"{url}: {exc}")
            continue
    raise RuntimeError(f"Failed probing {address}: {'; '.join(errors)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe live Ethereum Mainnet ERC-20 state for RWA contracts.")
    parser.add_argument("--lookback", type=int, default=2000, help="Block lookback for Transfer event sampling.")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = [probe_single_contract(entry, DEFAULT_RPCS, lookback_blocks=args.lookback) for entry in RWA_CONTRACTS]
    df = pd.DataFrame(rows)
    csv_path = DATA_DIR / "onchain_erc20_supply.csv"
    json_path = DATA_DIR / "onchain_erc20_supply.json"
    df.to_csv(csv_path, index=False)
    payload = {
        "probed_at_utc": rows[0]["probed_at_utc"] if rows else "",
        "network": "Ethereum Mainnet (chain_id=1)",
        "contract_count": len(rows),
        "contracts": rows,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved {len(rows)} live Ethereum contract probes to {csv_path} and {json_path}")
    print(df[["erc20_symbol", "decimals", "total_supply_tokens", "bytecode_bytes", "window_events"]].to_string(index=False))


if __name__ == "__main__":
    main()
