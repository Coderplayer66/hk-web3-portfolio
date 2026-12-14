#!/usr/bin/env python3
"""On-chain Ethereum JSON-RPC probe for official HK stablecoin contracts.

Reads live on-chain bytecode & ERC-20 metadata (`name`, `symbol`, `decimals`,
`totalSupply`) and recent `Transfer` event logs for Anchorpoint Financial Limited's
official HKDAP contract (`0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA`) via
keyless public Ethereum JSON-RPC endpoints.

Usage:
    python3 onchain_contract_probe.py --out hkdap_live_probe.json
    python3 onchain_contract_probe.py --rpc https://eth.drpc.org
    python3 onchain_contract_probe.py --self-test
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import requests

HKDAP_ADDRESS = "0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA"
DEFAULT_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://1rpc.io/eth",
    "https://eth.llamarpc.com",
    "https://eth-mainnet.g.alchemy.com/public",
]

SEL_NAME = "0x06fdde03"
SEL_SYMBOL = "0x95d89b41"
SEL_DECIMALS = "0x313ce567"
SEL_TOTAL_SUPPLY = "0x18160ddd"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO_TOPIC = "0x" + "0" * 64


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
    if len(raw) >= 64:
        offset = int.from_bytes(raw[:32], "big")
        if offset == 32 and len(raw) >= 64:
            str_len = int.from_bytes(raw[32:64], "big")
            payload = raw[64 : 64 + str_len]
            return payload.decode("utf-8", errors="replace").rstrip("\x00")
    return raw[:32].rstrip(b"\x00").decode("utf-8", errors="replace")


def summarize_transfer_logs(logs: list[dict], decimals: int) -> dict:
    mint_count = 0
    burn_count = 0
    transfer_count = 0
    unique_addrs: set[str] = set()
    total_minted = 0.0

    for log in logs:
        topics = log.get("topics", [])
        if len(topics) < 3:
            continue
        sender = "0x" + topics[1][-40:].lower()
        recipient = "0x" + topics[2][-40:].lower()
        amount = abi_decode_uint256(log.get("data", "0x0")) / (10 ** decimals)

        if topics[1].lower() == ZERO_TOPIC:
            mint_count += 1
            total_minted += amount
        elif topics[2].lower() == ZERO_TOPIC:
            burn_count += 1
        else:
            transfer_count += 1

        if sender != "0x" + "0" * 40:
            unique_addrs.add(sender)
        if recipient != "0x" + "0" * 40:
            unique_addrs.add(recipient)

    return {
        "total_events": len(logs),
        "mint_events": mint_count,
        "burn_events": burn_count,
        "p2p_transfer_events": transfer_count,
        "total_minted_tokens_in_window": round(total_minted, 4),
        "unique_non_zero_addresses": len(unique_addrs),
    }


def rpc_call(rpc_url: str, method: str, params: list, timeout: int = 15):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    resp = requests.post(rpc_url, json=payload, timeout=timeout)
    resp.raise_for_status()
    body = resp.json()
    if "error" in body:
        raise RuntimeError(f"RPC error ({method}): {body['error']}")
    return body["result"]


def _fetch_logs_gracefully(url: str, address: str, latest_block: int, decimals: int, lookback: int) -> tuple[int, dict | str]:
    """Attempt eth_getLogs with progressive lookback fallback so metadata reads never fail."""
    for window in (lookback, min(lookback, 1000), min(lookback, 200)):
        try:
            from_block = max(0, latest_block - window)
            logs = rpc_call(
                url,
                "eth_getLogs",
                [
                    {
                        "address": address,
                        "fromBlock": hex(from_block),
                        "toBlock": "latest",
                        "topics": [TRANSFER_TOPIC],
                    }
                ],
            )
            return window, summarize_transfer_logs(logs, decimals=decimals or 18)
        except Exception as exc:
            last_err = str(exc)
            continue
    return 0, f"eth_getLogs skipped ({last_err})"


def probe_contract(address: str, rpc_urls: list[str], log_lookback_blocks: int = 2_000) -> dict:
    """Query live contract bytecode, ERC-20 state, and recent Transfer activity."""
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

            used_window, log_summary = _fetch_logs_gracefully(
                url, address, latest_block, decimals, log_lookback_blocks
            )

            return {
                "probed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "rpc_endpoint": url,
                "contract_address": address,
                "latest_block": latest_block,
                "is_deployed_contract": is_contract,
                "bytecode_bytes": (len(code) - 2) // 2 if is_contract else 0,
                "erc20_name": name,
                "erc20_symbol": symbol,
                "erc20_decimals": decimals,
                "total_supply_tokens": round(human_supply, 4),
                "lookback_blocks": used_window,
                "transfer_activity_in_window": log_summary,
            }
        except Exception as exc:
            errors.append(f"{url}: {exc}")
            continue
    raise RuntimeError("All RPC endpoints failed:\n  " + "\n  ".join(errors))


def run_self_test() -> dict:
    text_bytes = b"HKDAP"
    encoded_str = (
        (32).to_bytes(32, "big")
        + len(text_bytes).to_bytes(32, "big")
        + text_bytes.ljust(32, b"\x00")
    )
    assert abi_decode_string("0x" + encoded_str.hex()) == "HKDAP"
    assert abi_decode_uint256("0x" + (6).to_bytes(32, "big").hex()) == 6

    sample_logs = [
        {
            "topics": [TRANSFER_TOPIC, ZERO_TOPIC, "0x" + "0" * 24 + "1111111111111111111111111111111111111111"],
            "data": "0x" + (10_000_000).to_bytes(32, "big").hex(),
        },
        {
            "topics": [
                TRANSFER_TOPIC,
                "0x" + "0" * 24 + "1111111111111111111111111111111111111111",
                "0x" + "0" * 24 + "2222222222222222222222222222222222222222",
            ],
            "data": "0x" + (2_500_000).to_bytes(32, "big").hex(),
        },
    ]
    summary = summarize_transfer_logs(sample_logs, decimals=6)
    assert summary["mint_events"] == 1
    assert summary["p2p_transfer_events"] == 1
    assert summary["total_minted_tokens_in_window"] == 10.0
    assert summary["unique_non_zero_addresses"] == 2
    return {"self_test": "PASS", "decoded_symbol": "HKDAP", "sample_log_summary": summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Live Ethereum RPC probe for HKDAP contract.")
    parser.add_argument("--address", default=HKDAP_ADDRESS, help="Target ERC-20 contract address.")
    parser.add_argument("--rpc", action="append", help="Custom Ethereum JSON-RPC URL(s).")
    parser.add_argument("--lookback", type=int, default=2_000, help="Block lookback for Transfer logs.")
    parser.add_argument("--out", help="Optional path to save JSON probe output.")
    parser.add_argument("--self-test", action="store_true", help="Run offline ABI/log decoder self-test.")
    args = parser.parse_args()

    if args.self_test:
        print(json.dumps(run_self_test(), indent=2))
        return

    rpcs = args.rpc if args.rpc else DEFAULT_RPCS
    result = probe_contract(args.address, rpcs, log_lookback_blocks=args.lookback)
    output_json = json.dumps(result, indent=2, ensure_ascii=False)
    print(output_json)
    if args.out:
        Path(args.out).write_text(output_json + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
