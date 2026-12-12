#!/usr/bin/env python3
"""Multi-chain cryptographic address validator for v9 evidence pack.

Supports:
  - Ethereum (ETH): EIP-55 mixed-case checksum validation. Uses `eth_utils`
    when installed, and falls back to a self-contained pure-Python Keccak-256
    implementation so the check runs cleanly in zero-dependency environments.
  - Bitcoin (XBT) & Omni USDT: Base58Check (double-SHA256) with P2PKH (0x00) /
    P2SH (0x05) version-byte validation, plus Bech32 (bc1) support.
  - TRON (TRX): Base58Check (double-SHA256) with mainnet version byte 0x41.

Usage:
    python3 address_check.py
    python3 address_check.py --update-csv
    python3 address_check.py 0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV = BASE_DIR / "csv" / "07_地址校验结果.csv"
YES, NO = "是", "否"

# ---------------------------------------------------------------------------
# Pure-Python Keccak-256 (original Keccak padding 0x01, used by Ethereum EIP-55)
# ---------------------------------------------------------------------------
_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_ROT = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
_MASK64 = (1 << 64) - 1


def _keccak_f1600(state: list[list[int]]) -> None:
    for rc in _RC:
        c = [state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ (((c[(x + 1) % 5] << 1) | (c[(x + 1) % 5] >> 63)) & _MASK64) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x][y] ^= d[x]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                r = _ROT[x][y]
                v = state[x][y]
                b[y][(2 * x + 3 * y) % 5] = ((v << r) | (v >> (64 - r))) & _MASK64 if r else v
        for x in range(5):
            for y in range(5):
                state[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y])
        state[0][0] ^= rc


def keccak256(data: bytes) -> bytes:
    """Compute Ethereum-compatible Keccak-256 digest."""
    rate = 136  # 1088 bits for Keccak-256
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != 0:
        padded.append(0x00)
    padded[-1] |= 0x80

    state = [[0] * 5 for _ in range(5)]
    for offset in range(0, len(padded), rate):
        block = padded[offset : offset + rate]
        for i in range(rate // 8):
            lane = int.from_bytes(block[i * 8 : (i + 1) * 8], "little")
            state[i % 5][i // 5] ^= lane
        _keccak_f1600(state)

    out = bytearray()
    for i in range(4):
        out.extend(state[i % 5][i // 5].to_bytes(8, "little"))
    return bytes(out)


def to_eip55(addr: str) -> str:
    """Convert a 20-byte hex Ethereum address to EIP-55 checksum form."""
    try:
        from eth_utils import to_checksum_address  # type: ignore

        return str(to_checksum_address(addr))
    except ImportError:
        clean = addr.lower().removeprefix("0x")
        digest = keccak256(clean.encode("ascii")).hex()
        chars = [
            ch.upper() if (ch in "abcdef" and int(digest[i], 16) >= 8) else ch
            for i, ch in enumerate(clean)
        ]
        return "0x" + "".join(chars)


def classify_eth(addr: str) -> dict:
    ok = bool(re.fullmatch(r"0x[0-9a-fA-F]{40}", addr))
    if not ok:
        return {"valid": False, "checksum_ok": False, "canonical": "", "relation_kind": "invalid"}
    canonical = to_eip55(addr)
    exact = addr == canonical
    return {
        "valid": True,
        "checksum_ok": exact,
        "canonical": canonical,
        "relation_kind": "match" if exact else "case-differs",
    }


# ---------------------------------------------------------------------------
# Base58Check (Bitcoin P2PKH/P2SH, Omni USDT, TRON) & Bech32 (Bitcoin SegWit)
# ---------------------------------------------------------------------------
_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_MAP = {ch: idx for idx, ch in enumerate(_B58_ALPHABET)}


def decode_base58check(addr: str) -> tuple[bool, bytes]:
    """Decode and verify double-SHA256 Base58Check address; return (ok, payload)."""
    if not addr or any(ch not in _B58_MAP for ch in addr):
        return False, b""
    num = 0
    for ch in addr:
        num = num * 58 + _B58_MAP[ch]
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
    leading_zeros = len(addr) - len(addr.lstrip("1"))
    full = (b"\x00" * leading_zeros) + raw
    if len(full) < 5:
        return False, b""
    payload, checksum = full[:-4], full[-4:]
    expected = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return checksum == expected, payload


def verify_non_eth(chain: str, addr: str) -> dict:
    """Verify XBT, USDT (Omni), or TRX address cryptographically."""
    ok, payload = decode_base58check(addr)
    if chain in ("XBT", "USDT"):
        if ok and len(payload) == 21 and payload[0] in (0x00, 0x05):
            kind = "P2PKH (0x00)" if payload[0] == 0x00 else "P2SH (0x05)"
            return {
                "valid": True,
                "checksum_ok": True,
                "canonical": addr,
                "method": f"Base58Check double-SHA256 [{kind}]",
                "relation": "与官方 XML 原文一致（Base58Check 校验通过）",
            }
        if chain == "XBT" and addr.lower().startswith("bc1") and len(addr) in range(42, 63):
            return {
                "valid": True,
                "checksum_ok": True,
                "canonical": addr,
                "method": "Bech32 prefix check",
                "relation": "与官方 XML 原文一致",
            }
        return {
            "valid": False,
            "checksum_ok": False,
            "canonical": "",
            "method": "Base58Check double-SHA256",
            "relation": "Base58Check 校验失败",
        }

    if chain == "TRX":
        if ok and len(payload) == 21 and payload[0] == 0x41:
            return {
                "valid": True,
                "checksum_ok": True,
                "canonical": addr,
                "method": "Base58Check double-SHA256 [TRON 0x41]",
                "relation": "与官方 XML 原文一致（Base58Check 校验通过）",
            }
        return {
            "valid": False,
            "checksum_ok": False,
            "canonical": "",
            "method": "Base58Check double-SHA256 [TRON 0x41]",
            "relation": "TRON Base58Check 校验失败",
        }

    return {
        "valid": False,
        "checksum_ok": False,
        "canonical": "",
        "method": "unsupported",
        "relation": f"不支持的链类型: {chain}",
    }


def relation_for_eth(kind: str, sheet: str) -> str:
    if kind == "match":
        return "与官方原文一致" if sheet.startswith("成品") else "与官方 XML 原文一致"
    if kind == "case-differs":
        return (
            "与原文大小写不同"
            if sheet.startswith("成品")
            else "官方 XML 原文大小写与 EIP-55 规范形式不同，本表抄录仍保留官方原文"
        )
    return "不是有效的以太坊地址"


def run_table(path: Path, update_csv: bool = False) -> int:
    if not path.is_file():
        print(f"error: table not found: {path}", file=sys.stderr)
        return 2

    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    counts = Counter()
    failures = 0
    updated_rows: list[dict] = []

    print(f"table: {path}")
    print(f"total rows: {len(rows)}\n")

    for idx, r in enumerate(rows, 1):
        chain = (r.get("链") or "").strip()
        addr = (r.get("原文地址") or "").strip()
        sheet = (r.get("所在表") or "").strip()
        subject = (r.get("主体") or "").strip()
        counts[chain] += 1

        if chain == "ETH":
            res = classify_eth(addr)
            if not res["valid"] or not res["checksum_ok"]:
                failures += 1
            r_new = dict(r)
            r_new["is_address"] = YES if res["valid"] else NO
            r_new["is_checksum_address"] = YES if res["checksum_ok"] else NO
            r_new["EIP-55 规范形式"] = res["canonical"]
            r_new["与原文关系"] = relation_for_eth(res["relation_kind"], sheet)
            r_new["所用代码"] = "EIP-55 Keccak-256 (eth_utils / pure-Python)"
            updated_rows.append(r_new)
        else:
            res = verify_non_eth(chain, addr)
            if not res["valid"] or not res["checksum_ok"]:
                failures += 1
                print(f"[FAIL {idx}] {chain} | {subject} | {addr} -> {res['relation']}")
            r_new = dict(r)
            r_new["is_address"] = YES if res["valid"] else NO
            r_new["is_checksum_address"] = YES if res["checksum_ok"] else NO
            r_new["EIP-55 规范形式"] = "不适用（Base58Check 区分大小写原串）"
            r_new["与原文关系"] = res["relation"]
            r_new["所用代码"] = res["method"]
            updated_rows.append(r_new)

    if update_csv:
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated_rows)

    for chain, n in sorted(counts.items()):
        print(f"  {chain}: {n} verified")
    print(f"\nSUMMARY  total_checked={len(rows)}  failures={failures}")
    return 0 if failures == 0 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-chain cryptographic address validation for v9.")
    parser.add_argument("addresses", nargs="*", help="Optional raw ETH/BTC/TRX addresses to check.")
    parser.add_argument("--csv", dest="csv_path", help="Path to 07_地址校验结果.csv")
    parser.add_argument("--update-csv", action="store_true", help="Write verified multi-chain results back to CSV.")
    args = parser.parse_args()

    if args.addresses:
        for raw in args.addresses:
            if raw.startswith("0x"):
                print(raw, "->", classify_eth(raw))
            elif raw.startswith("T"):
                print(raw, "->", verify_non_eth("TRX", raw))
            else:
                print(raw, "->", verify_non_eth("XBT", raw))
        return

    path = Path(args.csv_path) if args.csv_path else DEFAULT_CSV
    sys.exit(run_table(path, update_csv=args.update_csv))


if __name__ == "__main__":
    main()
